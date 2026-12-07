"""Fagan group D (CAPA-10): a cancelled job, draining the queue on close, and a thread-safe singleton."""
import asyncio
import threading

import pytest

from database.sqlite_adapter import SQLiteAdapter
from database.write_queue import WriteQueue
from services.models import Turn


@pytest.fixture
def clean_singleton():
    SQLiteAdapter.reset_instance()
    yield
    SQLiteAdapter.reset_instance()


async def test_a_cancelled_job_does_not_hang_its_caller_or_kill_the_worker():
    # D-12: a job that raises CancelledError used to end the worker and leave its caller waiting forever
    queue = WriteQueue()

    async def cancelled_job():
        raise asyncio.CancelledError

    async def fine_job():
        return "still working"

    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(queue.submit(cancelled_job), timeout=1)

    assert await asyncio.wait_for(queue.submit(fine_job), timeout=1) == "still working"
    await queue.stop()


async def test_aclose_finishes_queued_writes_before_closing_the_connection(tmp_path, clean_singleton):
    # D-13: closing used to cut the connection while writes were still queued
    adapter = SQLiteAdapter.get_instance(str(tmp_path / "drain.db"))
    writes = [asyncio.create_task(adapter.add_turn("s1", Turn(index=i, role="user", text=f"t{i}"))) for i in range(20)]
    await asyncio.sleep(0)  # let the writes reach the queue

    await adapter.aclose()

    assert [await write for write in writes] == list(range(1, 21))


def test_concurrent_first_calls_to_get_instance_build_one_adapter(tmp_path, monkeypatch, clean_singleton):
    # D-23: two threads could both see "no instance yet" and each open the database
    built = []
    original_init = SQLiteAdapter.__init__

    def slow_init(self, db_path):
        built.append(1)
        threading.Event().wait(0.05)  # widen the window in which a second thread could get in
        original_init(self, db_path)

    monkeypatch.setattr(SQLiteAdapter, "__init__", slow_init)
    path = str(tmp_path / "singleton.db")
    instances = []
    barrier = threading.Barrier(8)

    def grab():
        barrier.wait()
        instances.append(SQLiteAdapter.get_instance(path))

    threads = [threading.Thread(target=grab) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(built) == 1
    assert len({id(instance) for instance in instances}) == 1