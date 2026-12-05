# Thread-safety strategy (storage layer)

Requirements: REQ-Q05 / QR-05 (no lost or interleaved writes), risk R-04 (SQLite "database is locked").
Code: `backend/database/write_queue.py`, `backend/database/sqlite_adapter.py`.

## 1. Shared state
- The single SQLite connection owned by the `SQLiteAdapter` Singleton (one database file, one connection).
- The per-session rows in `sessions` / `turns`, in particular the turn count that `add_turn` returns.
- `Turn` objects passed between coroutines are `@dataclass(frozen=True)`, so they cannot change underneath a caller.

## 2. Concurrent operations
- `POST /sync` x N: many coroutines call `SQLiteAdapter.add_turn` at the same time.
- `POST /query` x N: many coroutines call `get_turns` while writes may be running.
- Blocking SQLite calls run in worker threads (`asyncio.to_thread`) so the event loop stays free while Gemini or the database is slow.

## 3. Mechanism
- **Single-writer queue:** `WriteQueue` holds an `asyncio.Queue` and exactly one worker task. `SQLiteAdapter.add_turn` submits its write as a job; the worker runs jobs one at a time, in submission order, and returns each result (or exception) to the caller that submitted it.
- Each write is one explicit transaction (`BEGIN IMMEDIATE` ... `COMMIT`, `ROLLBACK` on error) executed with parameterised SQL.
- A `threading.Lock` (`_conn_lock`) guards every use of the connection: a whole write transaction, and each read. Worker threads therefore never use the shared connection at the same time.
- WAL mode and a 5 s busy timeout are enabled on the connection.
- Errors: `sqlite3.Error` is translated to `StorageError` in `SQLiteAdapter._run`. The worker catches any job exception only to forward it to the awaiting caller, so one failed write cannot stop later writes.

## 4. Why it is correct
- One consumer means two writes never overlap, so there is no interleaving of `BEGIN`/`COMMIT` on the shared connection and no lock ordering (no deadlock).
- Jobs run in FIFO order, so concurrent writes to the same `(session_id, index)` end with the last submitted value (test below).
- `add_turn` returns the count inside the same transaction as the upsert, so concurrent `/sync` calls report distinct, correct counts.
- Reads take the same lock, so a read never runs while a write transaction is open: it sees only committed data, and two reads never use the connection together.
- Evidence of the problem the queue solves: before the queue existed, the 50-concurrent-writes tests failed with `sqlite3.OperationalError: cannot start a transaction within a transaction` (red commit of the concurrency pair in PR 3).

## 5. How it is tested
| Property | Test |
|---|---|
| Jobs never overlap; FIFO order; errors reach the caller; worker survives a failed job; `stop()` drains; restart after stop | `backend/tests/test_write_queue.py` |
| 50 concurrent writes lose nothing (REQ-Q05) | `test_50_concurrent_writes_lose_nothing` in `backend/tests/test_concurrency.py` |
| Distinct turn counts | `test_concurrent_writes_report_distinct_turn_counts` |
| Two interleaved sessions do not mix | `test_two_interleaved_sessions_do_not_mix` |
| Last submitted write wins for one index | `test_concurrent_writes_to_one_index_keep_the_last_submitted` |
| 100 concurrent reads succeed; reads during writes never fail and see a consistent prefix | `test_100_concurrent_reads_all_succeed`, `test_reads_during_writes_never_fail_and_see_a_consistent_prefix` in `test_concurrency.py` |
| 50 concurrent `/sync` and `/query` through the whole gateway | `backend/tests/test_gateway_integration.py` |

## Failure scenarios deliberately tested
Concurrency is only trustworthy if the failure paths are exercised too. Each scenario below has a named test; the two defects found along the way have red-run screenshots (`docs/evidence/r04-red-run.png`, `docs/evidence/capa01-red-run.png`).

| # | Failure scenario | Required behaviour | Test |
|---|---|---|---|
| 1 | A queued write job raises | The error reaches its caller and the worker keeps serving later jobs | `test_failing_job_raises_to_its_caller_and_the_worker_survives` in `test_write_queue.py` |
| 2 | The server stops while writes are pending | `stop()` waits for the pending jobs; the queue can be started again | `test_stop_waits_for_pending_jobs`, `test_queue_can_be_used_again_after_stop` in `test_write_queue.py` |
| 3 | A non-SQLite error occurs inside a transaction | The transaction still ends (no connection left mid-transaction) | `test_a_non_sqlite_error_still_ends_the_transaction` in `test_transaction_safety.py` |
| 4 | SQLite raises inside a transaction | Rolled back and reported as a `StorageError` | `test_a_sqlite_error_ends_the_transaction_and_becomes_a_storage_error` |
| 5 | The rollback itself fails | The original error is not hidden | `test_a_failing_rollback_does_not_hide_the_original_error` |
| 6 | The schema cannot be applied | A `StorageError`, not a raw database error | `test_a_schema_that_cannot_be_applied_raises_a_storage_error` |
| 7 | Reads overlap writes on the shared connection (CAPA-01) | No read fails and each sees a consistent prefix | `test_100_concurrent_reads_all_succeed`, `test_reads_during_writes_never_fail_and_see_a_consistent_prefix` in `test_concurrency.py` |
| 8 | Many writers hit one session at once (R-04) | Nothing lost, distinct turn counts, last write wins | `test_50_concurrent_writes_lose_nothing`, `test_concurrent_writes_report_distinct_turn_counts`, `test_concurrent_writes_to_one_index_keep_the_last_submitted` |
| 9 | The AI service answers too slowly | The total deadline fires even with an injected client | `test_a_slow_answer_hits_the_total_deadline_even_with_an_injected_client` in `test_gemini_timeout_and_ownership.py` |
| 10 | One shutdown hook fails | The other hooks still run and nothing sensitive is logged | `test_a_failing_hook_does_not_stop_the_others` in `test_shutdown.py` |

Scenarios 3 to 6 matter because the single connection is shared: a transaction left open by one failed request would break every later request.

## Rejected alternatives
- **`asyncio.Lock` around each write:** would also be correct and is simpler. We kept the queue because the M1 design (QR-05, REQ-Q05, R-04) promises a centralised message queue, and a queue gives explicit FIFO order and one place to forward errors.
- **New connection per request:** many writers, so "database is locked" errors (R-04).
- **Blocking SQLite calls directly inside coroutines:** hides the race (calls never interleave) but blocks the event loop while the database works.

## Defect found by the gateway tests (CAPA-01)
- **Symptom:** 100 concurrent reads, or reads during writes, raised `sqlite3.InterfaceError: bad parameter or other API misuse` (turned into `StorageError`, so `/query` would answer 500 under load).
- **Root cause:** the first version let reads bypass the queue and share the single connection from several worker threads at once, which sqlite3 does not allow. The earlier "known limitation" understated this (it described only dirty reads).
- **Fix:** `_conn_lock` around every read and every write transaction. Red test first (`test(storage): red - concurrent reads ...`), then the lock.

## Known limitations
- Reads wait for an in-progress write (they share one connection under a lock); fine for one local user and short transactions.
- The queue is unbounded (no back-pressure); acceptable for one local user.
- `get_turns` reads a session's whole history and the pruner trims it afterwards; fine for one local user, and a database-side limit is the first change if a session ever grows very large (Fagan D-18, recorded as accepted).