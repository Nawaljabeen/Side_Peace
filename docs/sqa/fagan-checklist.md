# Fagan Inspection Checklist (SE431)

> **Actual outcome (team report, 2026-11-22):** held at frozen `e0192a5`. Moderator Nawal, Author Nazaar, **Reader Ammar**, Recorder Mahvash, outside inspectors Bareera and Zouhair; 25 entries D-01..D-25, 3 Major. The role table below is the earlier planning record and was superseded by this.

Artifact: Nazaar's Storage + Gateway code, frozen at a recorded commit SHA (fill in at planning).
Roles: Moderator = Ammar, Author = Nazaar, Reader/Recorder = Nawal, plus one inspector from another team.

## Planning record
| Item | Value |
|---|---|
| Frozen commit SHA | `e0192a5` (merge of PR #28 on `main`), announced by the Author (Nazaar) |
| Roles | Moderator: Nawal Jabeen; Author: Nazaar Khalid; Reader: Ammar Zahid; Recorder: Mahvash; outside inspectors: Bareera and Zouhair |
| Scope (421 lines at the SHA, as listed by the Author) | `backend/database/sqlite_adapter.py` 108 (Singleton, lock and queue use; CAPA-01 area); `backend/database/write_queue.py` 49 (concurrency, REQ-Q05, Q06); `backend/database/session_manager.py` 27 (dependency injection); `backend/services/gemini_adapter.py` 64 (Adapter pattern, key handling, REQ-F02); `backend/api/error_handlers.py` 79 (error contract, REQ-Q02, Q08); `backend/api/query.py` 30 (`/query` route); `backend/api/sync.py` 16 (`/sync` route); `backend/api/schemas.py` 48 (validation, REQ-F05). Source: the Author's scope table; line counts are the Author's |
| Not in scope | everything else, including `main.py`, `server.py`, `settings.py`, `errors.py`, `llm_provider.py`, `base.py`, `memory_adapter.py`, `dependencies.py`, `health.py`, and the Moderator's own modules (`context_pruner.py`, `prompt_factory.py`, the side panel) |
| Preparation effort | about 150-200 lines/hour, so about 2-3 hours per inspector for 421 lines |
| Meeting date | 2026-11-22 (actual meeting; the earlier planning placeholders are superseded) |
| Outside inspector | Bareera and Zouhair (outside inspectors recorded by the team) |
| Author's overview | to be sent by the Author before the meeting |

### Known item declared by the Author before the inspection
`settings.py` accepts non-ASCII digits (`isdigit()`): reported in the PR #28 review and fixed in PR #35 (separate branch, after the frozen SHA). It is outside the frozen scope, so it is not an inspection finding; it is listed here for traceability only.

## Checklist (answer Yes / No / N/A per file, cite file:line for every No)
| # | Question | Defect type if No |
|---|---|---|
| C1 | Is every input validated at the boundary (type, range, length, allowed characters)? | validation |
| C2 | Are only specific exceptions caught (no bare `except:`, no `except Exception: pass`)? | error-handling |
| C3 | Are errors logged without secrets (no API key, no full prompt text)? | security |
| C4 | Is shared state protected (single writer queue, no unguarded mutable globals)? | concurrency |
| C5 | Are all SQL statements parameterised (no string formatting into SQL)? | security |
| C6 | Does each class have one responsibility, and do high-level modules depend on abstractions? | SOLID |
| C7 | Are names clear and consistent with the API contract (`session_id`, `turn`, `index`)? | naming |
| C8 | Is there dead code, commented-out code or unused imports? | logic |
| C9 | Does every logic branch have a test, and is each test meaningful? | logic |
| C10 | Can each function be traced to a requirement ID (REQ-F/Q)? | logic |
| C11 | Do error responses match `{error, message}` and the documented status codes? | validation |
| C12 | Are timeouts and provider failures mapped to the contract codes (429, 502, 504)? | error-handling |

## Defect log (log only real findings from the inspected code)
| ID | file:line | Description | Type | Severity | Found by | CAPA action | Owner | Due | Status | Fix commit |
|---|---|---|---|---|---|---|---|---|---|---|
| D-01 | `sqlite_adapter.py:106-108` | Rollback only handles `sqlite3.Error`; another error can leave the connection in a transaction. | error-handling | Major | Inspection team | CAPA-07: rollback for every failed transaction | Nazaar | Before M3 | Fixed; moderator verification not recorded | `3c83e21` |
| D-02 | `schemas.py:21` | `index` lacked an SQLite int64 upper bound, producing 500 instead of 422. | validation | Major | Inspection team | CAPA-07: bound index and test | Nazaar | Before M3 | Fixed; moderator verification not recorded | `fa181b9` |
| D-03 | `gemini_adapter.py:45-50` | Provider 408/504 mapped to bad response instead of timeout. | error-handling | Major | Inspection team | CAPA-08: typed timeout mapping | Nazaar | Before M3 | Fixed; moderator verification not recorded | `ab57efe` |
| D-04 | schema/turn-text boundary | NUL text was not rejected consistently at the boundary. | validation | Minor | Inspection team | CAPA-07: reject NUL text | Nazaar | Before M3 | Fixed; moderator verification not recorded | `66897a5` |
| D-05 | `error_handlers.py` | 405 responses lacked the required `Allow` header. | error-handling | Minor | Inspection team | CAPA-09: add header and regression test | Nazaar | Before M3 | Fixed; moderator verification not recorded | `eec46ca` |
| D-06 | — | Withdrawn during inspection. | — | — | Inspection team | None | — | — | Withdrawn | — |
| D-07 | `error_handlers.py` | Raw exception text could be logged. | security | Minor | Inspection team | CAPA-09: log exception type only | Nazaar | Before M3 | Fixed; moderator verification not recorded | `eec46ca` |
| D-08 | error-handler logging tests | Logging test did not prove that secret-bearing exception text was excluded. | error-handling | Minor | Inspection team | CAPA-09: negative log assertion | Nazaar | Before M3 | Fixed; moderator verification not recorded | `f969e73`, `eec46ca` |
| D-09 | catch-all 500 path | CORS allow header was absent on unexpected 500 responses. | error-handling | Minor | Inspection team | CAPA-09: CORS regression test and fix | Nazaar | Before M3 | Fixed; moderator verification not recorded | `1490e5d`, `be9282b` |
| D-10 | `_validation_message` | Unreachable empty-errors branch obscured the actual validation path. | logic | Minor | Inspection team | CAPA-09: remove dead branch | Nazaar | Before M3 | Fixed; moderator verification not recorded | `dbf4fe9` |
| D-11 | — | Withdrawn during inspection. | — | — | Inspection team | None | — | — | Withdrawn | — |
| D-12 | `write_queue.py` worker | A cancelled job could kill the queue worker. | concurrency | Minor | Inspection team | CAPA-10: resolve job outcome and retain worker | Nazaar | Before M3 | Fixed; moderator verification not recorded | `6096cbb` |
| D-13 | `WriteQueue.close` | Shutdown did not drain/close the queue safely. | concurrency | Minor | Inspection team | CAPA-10: async draining close and test | Nazaar | Before M3 | Fixed; moderator verification not recorded | `6096cbb` |
| D-14 | `gemini_adapter.py` diagnostics | Credentials/model failures were indistinguishable from retryable failures. | error-handling | Minor | Inspection team | CAPA-08: status-specific diagnostics and validation | Nazaar | Before M3 | Fixed; moderator verification not recorded | `e0d6ed9` |
| D-15 | injected Gemini client | Total timeout and client ownership were not enforced for injected clients. | concurrency | Minor | Inspection team | CAPA-08: one total deadline and owned-client close test | Nazaar | Before M3 | Fixed; moderator verification not recorded | `1f2e383` |
| D-16 | transaction safety tests | Non-SQLite rollback and initialization-failure paths lacked tests. | logic | Minor | Inspection team | CAPA-07: regression tests | Nazaar | Before M3 | Fixed; moderator verification not recorded | `c8f7671`, `3c83e21` |
| D-17 | default database-path use | Default path was duplicated/inconsistent. | naming | Minor | Inspection team | CAPA-11: one settings default | Nazaar | Before M3 | Fixed; moderator verification not recorded | `77afd26` (merged PR #64) |
| D-18 | `SessionManager.get_turns` | Turn retrieval had no recorded bound. | logic | Minor | Inspection team | CAPA-11: record/limit behaviour | Nazaar | Before M3 | Fixed/recorded; moderator verification not recorded | `f889331` (merged PR #64) |
| D-19 | `write_queue.py` docstring | Documentation was stale after the connection-lock change. | naming | Minor | Inspection team | CAPA-10: correct documentation | Nazaar | Before M3 | Fixed; moderator verification not recorded | `565b1cc` |
| D-20 | sync/query text validation | Blank-text handling differed between endpoints. | validation | Minor | Inspection team | CAPA-11: one blank-text rule | Nazaar | Before M3 | Fixed; moderator verification not recorded | `77afd26` (merged PR #64) |
| D-21 | empty-answer handling | Duplicate empty-answer checks created inconsistency risk. | logic | Minor | Inspection team | CAPA-11: document deliberate handling | Nazaar | Before M3 | Fixed/recorded; moderator verification not recorded | `f889331` (merged PR #64) |
| D-22 | `WriteQueue` capacity | Queue growth was unbounded. | concurrency | Minor | Inspection team | CAPA-10: bound it or record accepted limitation | Nazaar | Before M3 | Fixed/recorded in group D; moderator verification not recorded | `6096cbb` |
| D-23 | `SQLiteAdapter.get_instance` | Check-then-set singleton initialization was unlocked. | concurrency | Minor | Inspection team | CAPA-10: lock singleton initialization | Nazaar | Before M3 | Fixed; moderator verification not recorded | `6096cbb` |
| D-24 | error response headers | Errors lacked `Cache-Control: no-store`. | error-handling | Minor | Inspection team | CAPA-09: set no-store and test | Nazaar | Before M3 | Fixed; moderator verification not recorded | `eec46ca` |
| D-25 | backend module traceability | Requirement IDs were absent from source documentation. | naming | Minor | Inspection team | CAPA-11: add requirement IDs | Nazaar | Before M3 | Fixed; moderator verification not recorded | `f889331` (merged PR #64) |

## Actual metrics available from the team outcome

| Measure | Actual value | Calculation / limitation |
|---|---:|---|
| Lines inspected | 421 | Frozen scope at `e0192a5`. |
| Findings | 25 | 23 open findings plus 2 withdrawn entries (D-06, D-11). |
| Severity | 3 Major, 20 Minor | Open findings only. |
| Defect density | 54.63 open defects/KLOC | 23 / 0.421 KLOC; 59.38/KLOC if withdrawn entries are counted as logged entries. |
| Preparation time | approximately 6 inspector-hours | Three outside inspectors prepared about 2 hours each. |
| Meeting duration / rework time | not recorded | The team record gives 5-10 minutes per file but no actual total. |
| Meeting rate | not calculable | Requires actual meeting duration. |

Source: the SE431 report's inspection summary and CAPA table. A fix commit shows corrective action; only a recorded moderator re-run supports a **Verified** status, so the table does not claim verification where the record is absent.

## Phases and timing
Planning (week 8) -> overview (10 min) -> preparation (2-3 days, about 150-200 lines/hour) -> meeting (reader paraphrases, no fixing) -> rework -> follow-up verified by the moderator (week 10).
