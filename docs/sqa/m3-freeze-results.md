# M3 freeze results (all numbers for the submitted PDFs)

**Freeze code commit: `652f034`** (merge of PR #79, 2026-12-07). The `m3-baseline` tag is placed on the merge
of this document's PR. That merge changes only files under `docs/`, so every number below also describes the
tagged code. Use these figures in the SE423 and SE431 PDFs instead of the earlier pre-freeze values.

## Tests and coverage, from CI (not from a laptop)

GitHub Actions run [47867556295](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47867556295), push to
`main` at `652f034`, both jobs **success**. The coverage reports are stored as the run's `backend-coverage` and
`extension-coverage` artifacts. Extract: `static-analysis/ci_tests_coverage_652f034.txt`.

| Suite | Tests | Coverage |
|---|---|---|
| Backend (pytest) | **377 passed** | **99%** statements (532 statements, 2 missed) |
| Extension (vitest) | **322 passed** in 33 files | **99.49%** statements, **98.29%** branches, 100% functions, 99.47% lines |
| Side panel files (part of the extension run) | - | 100% statements and branches |

Change since the M3 handover baseline (`ab88416`: 332 backend tests / 99%; 319 extension tests / 99.22% statements,
97.85% branches): +45 backend tests, +3 extension tests, +0.27 points statements, +0.44 points branches.

## Static analysis at the freeze

Run on 2026-12-07 on a clean `git archive 652f034 backend` export, so no local virtual environment was scanned.
The commands are the same as in `static-analysis-final.md`, with one stated difference: this laptop has Python 3.13
(pylint 4.1.5, ruff 0.17.6), not 3.14. Raw output is in `static-analysis/*_652f034.txt`.

| Measure | Final report (after PR #65) | **Freeze `652f034`** | Note |
|---|---|---|---|
| Pylint score (source only) | 9.26/10 | **9.28/10** | |
| Pylint findings | 36 | **37** | 33 convention (18 missing function docstrings, 15 missing class docstrings) and 4 warnings (2 unused argument, 2 broad exception caught, both justified at the site). None is an error or a refactor-class finding. The one extra finding against the final report is a missing docstring in code merged with the Fagan group PRs between the static-analysis branch's base and `main`; at `d0e4d8c`, when PR #65 merged, the count was already 37 (traced and reproduced by Nawal on a clean clone). It is new code without a docstring, not a regression. |
| Ruff findings, project config | 5 | **5** | 3 × B008 (FastAPI `Depends` defaults, by design) and 2 × BLE001 (the deliberate catch-alls) |
| Bandit | 0 issues | **0 issues** in 695 lines | |
| Radon blocks at C or worse | 0 | **0** | average complexity A (2.48) |
| Radon B blocks | | `WriteQueue._run` 9, `Turn` 9, `GeminiAdapter.generate_response` 8, `Turn.__post_init__` 8, `load_settings` 7, `PromptFactory` 6 | all under 10 |
| ESLint (`npm run lint`) | 0 | **0** | |
| ESLint complexity > 10 | 0 | **0** | |
| Madge circular dependencies | 0 | **0** | |
| `npm audit --omit=dev` | 0 | **0 vulnerabilities** | |

## The three refactored functions (GQM M3.3, SE423 refactoring)

| Smell (owner) | Before | **At the freeze** | Evidence |
|---|---|---|---|
| `settings.load_env_file` (Nazaar) | radon C (11) at `ab88416` | **A (5)** | `refactor-load-env-file.md`, `whitebox-load-env-file.md` |
| `ExtensionBridge` constructor (Nawal) | ESLint 15 | **6** | `refactor-extension-bridge.md`; `npx eslint ... --rule '{"complexity":["warn",1]}' background/extensionBridge.js` |
| `SidePanelController.handleUserSubmit` (Ammar) | ESLint 7, triple staleness condition | **6**, condition defined once | `refactor-panel.md` |

## What is still recorded as "not recorded"

These are left as they are on purpose rather than estimated: Fagan meeting time and rework time
(`fagan-checklist.md`), and the team's `AI-..` rows in `docs/ai-usage-log.md`, which are held outside the repository.
