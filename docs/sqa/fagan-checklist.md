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
| _Detailed meeting record required_ | _not reconstructed_ | The authoritative row-level notes (file:line, type, finder, owner, dates and verification) are not stored in this repository. Do not backfill them from later commits. | — | — | — | — | — | — | — | — |

## Actual metrics available from the team outcome

| Measure | Actual value | Calculation / limitation |
|---|---:|---|
| Lines inspected | 421 | Frozen scope at `e0192a5`. |
| Findings | 25 | D-01 through D-25. |
| Major findings | 3 | The remaining severity split is not recorded here. |
| Defect density | 59.38 defects/KLOC | 25 / 0.421 KLOC. |
| Preparation time, meeting duration, rework time | not recorded | The planning estimate is not an actual measurement. |
| Meeting rate | not calculable | Requires the actual meeting duration. |

Later commits and PRs can corroborate that some findings were addressed, but they cannot truthfully recreate the missing meeting log. Obtain the original recorder's notes before claiming per-type counts, CAPA owners, due dates, or Verified status.

## Phases and timing
Planning (week 8) -> overview (10 min) -> preparation (2-3 days, about 150-200 lines/hour) -> meeting (reader paraphrases, no fixing) -> rework -> follow-up verified by the moderator (week 10).
