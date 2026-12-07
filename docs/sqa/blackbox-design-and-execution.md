# Black-box test design and execution report (SE431 M3)

Equivalence Partitioning (EP) and Boundary Value Analysis (BVA) applied to the inputs the extension
actually accepts. The execution result below is real pre-freeze evidence; it is not final-build evidence
until the same command is rerun on the `m3-baseline` tag.

**Executed on:** pre-freeze `main` at `b56c630` (see §6 — rerun and record the SHA at `m3-baseline`).
**Command:** `cd extension && npm test` · **Result: 32 files, 320 passed, 0 failed.**

Companion documents: `ui-blackbox-script.md` covers the manual UI script for the side panel (REQ-F04);
this report covers the input-validation surface of the DOM engine and the extension bridge.

> **Freeze update (2026-12-07):** `m3-baseline` now marks the M3 freeze; the code is commit `652f034`, and the CI test and coverage numbers for it are in `docs/sqa/m3-freeze-results.md`. The black-box cases in this report were executed on the commit named in it and were not re-executed separately at the tag.

> **Freeze correction (2026-12-06):** no `m3-baseline` tag exists in this repository yet. The statements
> below that call this build a freeze/tag are provisional and must not be used as submission evidence.
> The merged pre-freeze build is `main` at `b56c630`; its CI reports 32 files and 320 passing tests.

---

## 1. Method and scope

Four inputs cross a trust boundary in the extension and are therefore the black-box surface worth
partitioning:

| Input | Where it enters | Contract limit |
|---|---|---|
| Session id | Derived from the Gemini chat, sent on every request | 1–64 chars of `A-Za-z0-9_-` |
| Side question text | Typed by the user into the panel | 1–2000 characters, not blank |
| Chat turn | Parsed from the Gemini DOM | `index` integer ≥ 0; `role` is `user` or `model`; `text` 1–20000 characters |
| Debouncer delay | Configuration of the DOM engine | finite number ≥ 0 |

For each, the valid range is one partition and each distinct way of being invalid is another (EP), and the
values immediately inside and outside each limit are tested (BVA). The limits are not invented for this
report: they come from `docs/api-contract.md` and are the same constants the backend validates against, so
a case passing here and failing there would be a contract defect.

Every case below is **automated**, so the report is reproducible rather than a record of something done
once by hand.

## 2. Session id — `extensionBridge.validation.test.js`

Requirement: **REQ-F02** (route side-queries through the gateway), contract rule `session_id`.

| ID | Technique | Partition / boundary | Input | Expected | Result |
|---|---|---|---|---|---|
| BB-S01 | BVA | lower boundary, inside | `"a"` (length 1) | accepted, request sent | Pass |
| BB-S02 | BVA | upper boundary, inside | 64 characters | accepted, request sent | Pass |
| BB-S03 | EP | valid character classes | `"Az09_-"` | accepted | Pass |
| BB-S04 | BVA | lower boundary, outside | `""` (length 0) | `ValidationError`, **nothing sent** | Pass |
| BB-S05 | BVA | upper boundary, outside | 65 characters | `ValidationError`, nothing sent | Pass |
| BB-S06 | EP | disallowed character — space | `"a b"` | `ValidationError`, nothing sent | Pass |
| BB-S07 | EP | disallowed character — slash | `"a/b"` | `ValidationError`, nothing sent | Pass |
| BB-S08 | EP | disallowed character — non-ASCII | `"é"` | `ValidationError`, nothing sent | Pass |
| BB-S09 | EP | wrong type | `7` | `ValidationError`, nothing sent | Pass |
| BB-S10 | EP | absent | `undefined` | `ValidationError`, nothing sent | Pass |

Each rejection case asserts **`fetchFn` was not called**. Rejecting the value is not sufficient: an invalid
request must never reach the network.

## 3. Side question text — `extensionBridge.validation.test.js`

Requirement: **REQ-F02**, **REQ-F04**; contract rule `/query` text 1–2000.

| ID | Technique | Partition / boundary | Input | Expected | Result |
|---|---|---|---|---|---|
| BB-Q01 | BVA | lower boundary, inside | 1 character | accepted | Pass |
| BB-Q02 | BVA | upper boundary, inside | 2000 characters | accepted | Pass |
| BB-Q03 | BVA | lower boundary, outside | `""` | `ValidationError`, nothing sent | Pass |
| BB-Q04 | EP | whitespace-only | `"   \n\t"` | `ValidationError`, nothing sent | Pass |
| BB-Q05 | BVA | upper boundary, outside | 2001 characters | `ValidationError`, nothing sent | Pass |
| BB-Q06 | EP | wrong type | `123` | `ValidationError`, nothing sent | Pass |
| BB-Q07 | EP | absent | `null` | `ValidationError`, nothing sent | Pass |

BB-Q04 is the case worth noting: whitespace-only text is inside the length partition but outside the
"not blank" rule, so it needs its own partition. It was also the case that drove a backend decision — a
blank question must return a 422 validation error rather than reaching the model and producing a 500.

## 4. Chat turn — `extensionBridge.validation.test.js`

Requirement: **REQ-F01** (parse without altering the page), **REQ-F03** (persist turns); contract rules for
`index`, `role`, `text`.

| ID | Technique | Partition / boundary | Input | Expected | Result |
|---|---|---|---|---|---|
| BB-T01 | BVA | index lower boundary, inside | `index: 0` | accepted | Pass |
| BB-T02 | EP | index, typical | `index: 5000` | accepted | Pass |
| BB-T03 | EP | role, second valid value | `role: "model"` | accepted | Pass |
| BB-T04 | BVA | text lower boundary, inside | 1 character | accepted | Pass |
| BB-T05 | BVA | text upper boundary, inside | 20000 characters | accepted | Pass |
| BB-T06 | BVA | index lower boundary, outside | `index: -1` | `ValidationError`, nothing sent | Pass |
| BB-T07 | EP | index not an integer | `index: 1.5` | `ValidationError`, nothing sent | Pass |
| BB-T08 | EP | index wrong type | `index: "0"` | `ValidationError`, nothing sent | Pass |
| BB-T09 | EP | index absent | field missing | `ValidationError`, nothing sent | Pass |
| BB-T10 | EP | role outside the set | `role: "robot"` | `ValidationError`, nothing sent | Pass |
| BB-T11 | EP | role absent | field missing | `ValidationError`, nothing sent | Pass |
| BB-T12 | BVA | text lower boundary, outside | `""` | `ValidationError`, nothing sent | Pass |
| BB-T13 | BVA | text upper boundary, outside | 20001 characters | `ValidationError`, nothing sent | Pass |
| BB-T14 | EP | text wrong type | `5` | `ValidationError`, nothing sent | Pass |
| BB-T15 | EP | turn absent / wrong type | `null`, `"turn"` | `ValidationError`, nothing sent | Pass |

## 5. DOM engine inputs

### 5.1 Parser root and page state — `turnParser.resilience.test.js`
Requirement: **REQ-F01**, **REQ-Q01**; risk **R-01**.

| ID | Technique | Partition | Input | Expected | Result |
|---|---|---|---|---|---|
| BB-P01 | EP | invalid roots | `null`, `undefined`, `{}`, `"not a node"` | returns `[]`, no exception | Pass |
| BB-P02 | EP | page with no chat | empty document | returns `[]` | Pass |
| BB-P03 | EP | answer still streaming | model turn with no text | that turn skipped | Pass |
| BB-P04 | EP | Gemini structure changed | changed-structure fixture | same turns via fallback selectors | Pass |
| BB-P05 | EP | a selector the browser rejects | `"::not-a-selector("` first in the list | skipped, next selector used | Pass |
| BB-P06 | BVA | text at the contract cap | text longer than the limit | truncated to 20000 | Pass |
| BB-P07 | — | contract agreement | `MAX_TURN_TEXT_LENGTH` | equals the 20000 in `api-contract.md` | Pass |
| BB-P08 | — | read-only guarantee | any page | host DOM unmodified | Pass |

BB-P04 and BB-P05 are the mitigation evidence for R-01 (Gemini silently changes its DOM): the parser is
tested against a fixture captured from the real page **and** one with a deliberately changed structure.

### 5.2 Debouncer delay — `textDebouncer.test.js`
Requirement: **REQ-Q01** / QR-01.

| ID | Technique | Partition / boundary | Input | Expected | Result |
|---|---|---|---|---|---|
| BB-D01 | BVA | lower boundary, inside | delay `0` | accepted, fires on the next tick | Pass |
| BB-D02 | BVA | lower boundary, outside | delay `-1` | `RangeError` | Pass |
| BB-D03 | EP | not a finite number | `NaN`, `Infinity` | `RangeError` | Pass |
| BB-D04 | EP | wrong type | `"300"`, `null`, `undefined` | `TypeError` | Pass |
| BB-D05 | EP | callback not callable | non-function | `TypeError` | Pass |

### 5.3 Session id derivation — `sessionId.test.js`
Requirement: **REQ-F02**; risk **R-05**.

| ID | Technique | Partition / boundary | Input | Expected | Result |
|---|---|---|---|---|---|
| BB-I01 | EP | same chat, different tabs | two tabs, one chat | same session id | Pass |
| BB-I02 | EP | different chats | two chat ids | different session ids | Pass |
| BB-I03 | EP | characters the backend refuses | chat id with such characters | replaced; id stays valid | Pass |
| BB-I04 | BVA | id length at the limit | 62-character chat id fits; 63+ is cut | never exceeds 64 | Pass |
| BB-I05 | BVA | tab id boundaries | tab id `0` and a very large tab id | valid id produced | Pass |

BB-I04 is the one that connects back to §2: the derivation can never produce a session id that BB-S05
would reject, so the two layers agree by construction rather than by luck.

## 6. Execution

| | |
|---|---|
| Build under test | pre-freeze `main` at `b56c630`; no `m3-baseline` tag exists yet |
| Command | `cd extension && npm test` |
| Result | **32 test files, 320 tests, 320 passed, 0 failed** |
| Cases in this report | 45, all automated, all passing |
| Failures and resulting defects | None at this run. Defects found by earlier runs of these cases are recorded in the CAPA log |

Because every case is automated, the whole report is re-executed by CI on every push: these results are
not a one-off manual pass but a gate that stays closed.

## 7. Traceability

| Requirement | Cases |
|---|---|
| REQ-F01 — parse the conversation without altering the host page | BB-T01…T15, BB-P01…P08 |
| REQ-F02 — route side-queries through the gateway | BB-S01…S10, BB-Q01…Q07, BB-I01…I05 |
| REQ-F03 — persist turns to the schema | BB-T01…T15 |
| REQ-F04 — isolated panel UI | BB-Q01…Q07, plus the manual script in `ui-blackbox-script.md` |
| REQ-Q01 / QR-01 — no main-thread freeze | BB-D01…D05, BB-P06 |

**Two requirement IDs could not be traced at the time of writing.** `REQ-F05` is referenced by
`backend/api/schemas.py` and by the Fagan scope table, and `REQ-Q07` by the CAPA-01 work, but neither is
defined in the M1 RTM; `REQ-Q06` and `REQ-Q08` appear in the Fagan checklist with no definition either.
Cases BB-T06…T14 and BB-S04…S10 are the natural owners of `REQ-F05` once it is defined. This is recorded
here rather than resolved by guessing, and the final RTM should define those IDs or remove the references.

## 8. Limitations

- These cases exercise the extension's validation layer. The backend's equivalent boundaries are covered
  separately by `test_schemas.py` and `test_models.py`; the two sets share the same constants, which is
  what makes the contract one rule rather than two.
- The manual UI script (`ui-blackbox-script.md`) was run with Gemini not signed in for its automated pass;
  its limitations are recorded in that document.
- Partitions here are over single inputs. Combinations of invalid inputs are not enumerated, on the
  grounds that the first validation failure short-circuits the request.
