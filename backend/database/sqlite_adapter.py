"""SQLite storage adapter (Singleton).

One adapter object owns the one connection to the database file. Parameterised SQL only.
I/O runs in a worker thread (asyncio.to_thread) so the event loop is never blocked.
All writes go through one WriteQueue (FIFO), and every use of the connection takes a lock, so reads
and writes never touch it at the same time (see docs/thread-safety.md).
"""
import asyncio
import logging
import sqlite3
import threading
import settings
from pathlib import Path

from database.base import AbstractStorageAdapter
from database.write_queue import WriteQueue
from errors import StorageError
from services.models import Turn

logger = logging.getLogger("sidepeace")

DEFAULT_DB_PATH = "sidepeace.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class SQLiteAdapter(AbstractStorageAdapter):
    _instance: "SQLiteAdapter | None" = None
    _instance_lock = threading.Lock()  # two threads must not both build the first instance

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        # isolation_level=None: we issue BEGIN/COMMIT ourselves. check_same_thread=False:
        # worker threads share the connection, taking turns under _conn_lock (see below).
        try:
            self._conn = sqlite3.connect(db_path, check_same_thread=False, isolation_level=None, timeout=5.0)
        except sqlite3.Error as exc:
            logger.error("cannot open database: %s", exc)
            raise StorageError("cannot open the database") from exc
        try:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        except sqlite3.Error as exc:
            self._conn.close()
            logger.error("cannot initialise database: %s", exc)
            raise StorageError("cannot open the database") from exc
        # One connection is shared by worker threads, and sqlite3 connections do not tolerate two threads
        # using them at once. The lock makes every read and every write transaction take its turn.
        self._conn_lock = threading.Lock()
        self._writes = WriteQueue()

    @classmethod
    def get_instance(cls, db_path: str | None = None) -> "SQLiteAdapter":
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = cls(db_path or settings.DEFAULT_DB_PATH)
            elif db_path is not None and db_path != cls._instance._db_path:
                raise StorageError("the storage adapter is already open on a different database file")
            return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Close and forget the instance. Used by tests and at application shutdown."""
        if cls._instance is not None:
            cls._instance.close()
            cls._instance = None

    @classmethod
    async def areset_instance(cls) -> None:
        instance = cls._instance
        if instance is not None:
            await instance.aclose()
        cls.reset_instance()

    def close(self) -> None:
        self._conn.close()

    async def aclose(self) -> None:
        """Let queued writes finish, then close the connection."""
        await self._writes.stop()
        self.close()

    async def get_turns(self, session_id: str) -> list[Turn]:
        return await self._run(self._get_turns_sync, session_id)

    async def add_turn(self, session_id: str, turn: Turn) -> int:
        return await self._writes.submit(lambda: self._run(self._add_turn_sync, session_id, turn))

    async def _run(self, func, *args):
        """Run a blocking SQLite call in a worker thread; translate sqlite3 errors."""
        try:
            return await asyncio.to_thread(func, *args)
        except sqlite3.Error as exc:
            logger.error("storage operation failed: %s", exc)
            raise StorageError("storage operation failed") from exc

    def _get_turns_sync(self, session_id: str) -> list[Turn]:
        with self._conn_lock:
            rows = self._conn.execute(
                "SELECT idx, role, text FROM turns WHERE session_id = ? ORDER BY idx", (session_id,)
            ).fetchall()
        return [Turn(index=idx, role=role, text=text) for idx, role, text in rows]

    def _add_turn_sync(self, session_id: str, turn: Turn) -> int:
        with self._conn_lock:
            return self._add_turn_locked(session_id, turn)

    def _add_turn_locked(self, session_id: str, turn: Turn) -> int:
        self._conn.execute("BEGIN IMMEDIATE")
        committed = False
        try:
            self._conn.execute("INSERT OR IGNORE INTO sessions(session_id) VALUES (?)", (session_id,))
            self._conn.execute(
                "INSERT INTO turns(session_id, idx, role, text) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(session_id, idx) DO UPDATE SET role = excluded.role, text = excluded.text",
                (session_id, turn.index, turn.role, turn.text),
            )
            (count,) = self._conn.execute(
                "SELECT COUNT(*) FROM turns WHERE session_id = ?", (session_id,)
            ).fetchone()
            self._conn.execute("COMMIT")
            committed = True
        finally:
            # Whatever went wrong (a SQLite error or not), never leave the shared connection inside a transaction.
            if not committed:
                self._rollback_quietly()
        return count

    def _rollback_quietly(self) -> None:
        """Roll back; if even that fails, log it and let the original error reach the caller."""
        try:
            self._conn.execute("ROLLBACK")
        except sqlite3.Error as exc:
            logger.error("rollback failed: %s", exc)
