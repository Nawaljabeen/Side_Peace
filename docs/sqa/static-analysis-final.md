# Static analysis: final report (SE431 Milestone 3)

Companion to `static-analysis-baseline.md`, which stays as the Milestone 2 record. This report covers the
M3 pass: what was fixed, what was resolved by configuration, what is justified and deliberately left
visible, and the before/after numbers from real tool output.

**Before:** `main` at `ab88416` (tag `m2-baseline`).
**After:** branch `fix/static-analysis-baseline`.
**Re-run required at the freeze:** every number here must be regenerated on the `m3-baseline` tag, because
one complexity finding is still being removed by refactoring work landing separately (group E).

Raw tool output is in `static-analysis/`, before-state files suffixed `_ab88416`. Interpreter and tool
versions are in `static-analysis/tool-versions.txt`.

---

## 1. Tools, commands and environment

| Area | Tool | Command (run from `backend/` or `extension/`) |
|---|---|---|
| Python quality | Pylint | `py -3.14 -m pylint --ignore=tests --recursive=y .` |
| Python lint / imports | Ruff | `py -3.14 -m ruff check .` |
| Python security | Bandit | `py -3.14 -m bandit -r . -x tests` |
| Python complexity | Radon | `py -3.14 -m radon cc . -s -nB --exclude "tests/*"` |
| JavaScript quality | ESLint | `npm run lint` |
| JavaScript complexity (limit 10) | ESLint `complexity` rule | `npx eslint --no-config-lookup --parser-options=ecmaVersion:latest,sourceType:module --rule '{"complexity":["warn",10]}' background content shared sidepanel` |
| JavaScript cycles (REQ-Q04) | Madge | `npx madge --circular --extensions js .` |
| Dependencies | npm audit | `npm audit --omit=dev` |
| Manifest scope (REQ-Q03) | Automated test | `npm test -- manifest` |

Since M2 the Python tool limits live in **`backend/pyproject.toml`** rather than in each member's defaults,
so local runs and CI agree. Nothing is disabled globally there; findings that are correct-by-design are
disabled at the site with a reason comment so they stay visible in review.

**Environment matters, and two runs proved it.** The analysis must run on an interpreter meeting the
project's declared floor, with the project's dependencies installed, or it reports findings that describe
the machine rather than the code. Both failure modes appeared while producing this report:

| Attempt | Spurious findings | Cause |
|---|---|---|
| Python 3.10 with dependencies | `E1101` *asyncio has no 'timeout' member*, plus `W0212` on the Singleton accessor | `asyncio.timeout` requires **Python 3.11+**; `gemini_adapter.py` uses it for the total request deadline. The finding is correct *for 3.10* — which is evidence the README's minimum version is real and enforced by the code, not merely documented. `W0212` is an astroid inference difference across versions. |
| Python 3.14 without dependencies | 12 × `E0401` *unable to import fastapi / uvicorn / starlette* | Lint tools installed into the interpreter, project requirements not. Error-level findings, so the score fell to 7.00/10. |
| **Python 3.14 with dependencies** | **none** | The run this report uses. |

Analysis ran on Python 3.14; CI runs 3.12. Both are above the declared 3.12 floor, and the backend suite
passes on both.

## 2. Before and after

| Metric | Before (`ab88416`) | After | Change |
|---|---|---|---|
| **Pylint findings (source only)** | **86** | **36** | −50 |
| **Pylint score** | **8.23/10** | **9.26/10** | +1.03 |
| **Ruff findings, project config** | **25** | **5** | −20 |
| Ruff findings, default rule set | 7 | 5 | −2 |
| Bandit issues | 0 in 658 lines | 0 in 658 lines | — |
| Radon: blocks / average / above V(G) 10 | 79 / A (2.44) / **1** | 79 / A (2.44) / 1 | group E |
| ESLint problems | 0 | 0 | — |
| ESLint functions above complexity 10 | 1 | 1 | group E |
| Circular dependencies (REQ-Q04) | 0 | 0 | — |
| npm audit vulnerabilities | 0 | 0 | — |
| Backend test suite | 332 passed, 99% | **332 passed, 99%** | unchanged — no behaviour altered |

The Ruff count *rises* from 7 to 25 the moment the configuration lands, before falling to 5. That is not an
error: the M2 baseline used Ruff's default rule set, and the M3 configuration widens the selection to
`E, F, W, I, B, BLE, C4, UP`. The `W` group is what surfaces the 18 missing final newlines that Pylint had
been reporting all along as `C0304`. Measured under one rule set throughout, the movement is 25 → 5.

No test changed and none was added in this pass, which is the point: static-analysis remediation must be
behaviour-preserving. That is why these commits carry no red/green pair.

**One invocation note, which is itself an argument for the configuration.** Before `backend/pyproject.toml`
existed, where Ruff was invoked from changed its answer: run from the repository root it could not resolve
`errors`, `services`, `database` and `api` as first-party packages and reported **16** findings, nine of them
`I001` import-ordering issues that do not exist; run from `backend/` — the package root, since `pytest.ini`
sets `pythonpath = .` — it reported the true **7**. With the configuration file in place Ruff anchors
first-party resolution to `backend/` wherever it is invoked, so both working directories now give the same
result. An analysis whose findings depend on the operator's current directory is not a usable quality gate,
and that is now fixed rather than worked around.

Pylint still has to be run **from `backend/`**: its module resolution depends on the working directory, and
from the repository root it reports the twelve `E0401` import errors described above.

## 3. Actions taken

| Commit | Effect |
|---|---|
| `docs(sqa): capture the static-analysis before-state at ab88416` | Raw Pylint and Ruff output plus tool versions for the before column |
| `chore(backend): configure ruff and pylint, line length 120` | `backend/pyproject.toml`: line length 120, `tests` excluded, Ruff rules `E,F,W,I,B,BLE,C4,UP` |
| `chore(backend): apply ruff auto-fixes - import order and final newlines` | 20 auto-fixes; no behaviour change |
| `docs(backend): justify the by-design lint findings at the site` | 9 inline justifications and 2 module docstrings |

## 4. Dispositions

Every finding falls into one of five groups. Per-finding rows for the M2 baseline remain in
`static-analysis-baseline.md`. Grouping them here is deliberate: 86 single-line rows obscured the four
findings that actually needed a decision.

### Group A — fixed mechanically (22)
Missing final newlines (`C0304` / `W292`, 18) and import-block ordering (`I001`, 2), both applied by
`ruff check . --fix` rather than by hand, plus missing module docstrings (`C0114`, 2 — `main.py`,
`api/health.py`). All behaviour-preserving.

### Group B — resolved by configuration (22)
`C0301 line-too-long`, 22 findings between 102 and 116 characters against Pylint's default limit of 100.

**A configuration decision, not 22 defects fixed.** The project had no configured line-length standard, so
the tool was measuring against its own default rather than anything the team had agreed. The standard is
now **120 characters**, recorded in `backend/pyproject.toml`, chosen because the codebase uses descriptive
names and full-sentence error messages and because **no line in the codebase exceeds 120** — the limit
codifies the existing style rather than excusing an outlier. Violations will now be caught, which was not
true before.

### Group C — correct by design, justified at the site (8)
Disabled inline with a reason comment, so the justification travels with the code:

| Finding | Where | Why it is correct |
|---|---|---|
| `too-few-public-methods` ×2 | `MessageReader`, `MessageWriter` (`database/base.py`) | **Interface Segregation.** One method each is the entire point; merging them would be the defect the split exists to prevent. This rule directly contradicts the ISP evidence claimed for SE423 SOLID. |
| `too-few-public-methods` | `Pruner` protocol (`database/session_manager.py`) | Structural type carrying exactly the one method `SessionManager` depends on (DIP). |
| `too-few-public-methods` ×3 | `ContextPruner`, `AbstractLLMProvider`, `PromptFactory` | Single Responsibility; `AbstractLLMProvider` is also the OCP extension point — a new provider is a new subclass. |
| `abstract-method` ×2 | `AbstractStorageAdapter` (`database/base.py`) | Abstract by design: it composes the two interfaces and is never instantiated. `SQLiteAdapter` and `InMemoryAdapter` implement both, verified by `test_storage_contract.py` running one contract suite against both. |

### Group D — justified and deliberately left visible (36 Pylint, 5 Ruff)
Not silenced; a reviewer or inspector should still see them and be able to challenge the reasoning.

| Finding | Count | Justification |
|---|---|---|
| `missing-class-docstring` / `missing-function-docstring` | 32 | The contracts are documented once, on the abstractions: `database/base.py` and `services/llm_provider.py` carry a docstring on every abstract method, and `docs/api-contract.md` is the authority for the HTTP surface. Repeating those sentences on each implementation would create two places to update and a drift risk. Module-level docstrings explaining why each module exists are present throughout. |
| `broad-exception-caught` / `BLE001` | 2 + 2 | Both are process boundaries where catching broadly is the requirement, not a lapse. `write_queue.py:43` forwards **any** job error back to the submitting caller — a consumer that let one job's exception escape would kill the single consumer task and silently stop every later write. `main.py:39` is the catch-all handler whose purpose is to turn anything unexpected into the contract's `{error, message}` shape rather than leak a traceback (REQ-Q02). Both are commented at the site, and both were declared and accepted at the Fagan inspection, whose checklist item C2 asks about blind excepts. |
| `unused-argument` | 2 | Framework-required signatures: the FastAPI lifespan callback receives `app`, an exception handler receives `request`, whether or not the body uses them. Removing them breaks the framework contract. |
| `B008` Depends-in-defaults | 3 | The documented FastAPI dependency-injection idiom. Ruff's warning targets general Python; following it here would mean abandoning FastAPI's DI, which is what supplies the testability the backend relies on. |

### Group E — handed to the refactoring work (2)
Real findings, removed under the SE423 refactoring criterion rather than here, so this report must be
re-run once both land.

| Finding | Before | Status | Owner |
|---|---|---|---|
| Radon `settings.load_env_file` | **C (11)** — the only Python block above the threshold | **Done, pending merge.** Branch `refactor/load-env-file` extracts `_parse_env_line` and `_strip_quotes`, taking it to **A (5)** with the new helpers at A (5) and A (4) — **0 Python blocks above V(G) 10**. Verified: merges into this branch without conflict; combined suite 353 passed; combined Pylint 9.27/10 with no new findings | Nazaar |
| ESLint `ExtensionBridge` constructor | **complexity 15** — the only JS function above the limit | Open — extract option validation to reach ≤10 | Nawal |

## 5. Traceability

| Requirement | Evidence from this pass |
|---|---|
| REQ-Q03 / QR-03 — content scripts restricted to the LLM host | Manifest test passes within the extension suite; `host_permissions` limited to `https://gemini.google.com/*` and `http://localhost:8000/*` |
| REQ-Q04 / QR-04 — 0 circular dependencies between core modules | Madge: no circular dependency found; Pylint reports no `R0401` |
| REQ-F02 / REQ-Q02 — no key exposure, graceful failures | Bandit: 0 issues in 658 lines; the key is read only in `settings.py`, hidden from `repr`, and sent only in the `x-goog-api-key` header |

## 6. Re-run checklist at the `m3-baseline` freeze

1. Both group E items merged.
2. Re-run all nine commands in §1 on the tag; save output to `static-analysis/` with an `_m3baseline` suffix.
3. Update §2 — expect Radon "above V(G) 10" and ESLint "functions above complexity 10" to both reach **0**.
4. Confirm the backend suite at 353+ passed and the extension at 319+.
5. Check that no new finding arrived from the weekend's other commits.
6. Record the interpreter and tool versions used for the final run.
