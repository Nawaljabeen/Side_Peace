# GQM measurement program (SE431)

## Measurement goal

Analyze the **SidePeace verification process** for the purpose of **evaluating** it with respect to **defect-detection effectiveness and code quality**, from the viewpoint of **the development team**, in the context of the **SE423/SE431 M1-M3 project**.

This is an evidence-led snapshot, not a prediction. Values are linked to the commit, PR, or command that produced them. A field marked **not recorded** is deliberately left that way: it must not be replaced with an estimate in the submitted report.

## Questions, measures and collected data

| Question | Metric | Actual data | Source and interpretation boundary |
|---|---|---|---|
| Q1. Which verification activity found defects? | M1.1 defects found by activity | Fagan: 25 recorded entries, of which 3 are Major. PR review: the non-ASCII `isdigit()` defect was reported in review and fixed in PR #35. Automated test/CAPA evidence includes CAPA-01 (concurrent SQLite reads) and the later test for non-ASCII numeric input. | `docs/sqa/fagan-checklist.md` outcome note; merged PR #35; commit `c7e47fe`. The Fagan table still lacks row-level type/activity fields, so a defensible per-type or per-activity distribution is **not recorded**. |
|  | M1.2 inspection defect density | **59.38 defects/KLOC** = 25 / 0.421 KLOC. | 421 inspected lines and 25 entries are recorded in the checklist. This is a density for the inspection scope, not for the whole codebase. |
|  | M1.3 escaped defects | **2 known escaped issues:** CAPA-01 concurrency reads; non-ASCII digits accepted by `isdigit()`. | Both were caught after the original implementation, then given regression tests. |
|  | M1.4 inspection cost | Preparation, meeting hours and rework time: **not recorded**. | The planning estimate (2-3 hours/inspector) is not actual effort and cannot be used as a cost metric. |
| Q2. Is the automated suite strong enough to rely on? | M2.1 basis-path execution | **14/14** current white-box tests passed on 2026-12-06. `GeminiAdapter.generate_response` is Radon **B (8)**. | `backend/tests/test_whitebox_paths.py`; `python -m radon cc backend/services/gemini_adapter.py -s`; run output retained in the work log. |
|  | M2.2 TDD discipline | **93 `red -` commits and 93 `green -` commits** across reachable history at measurement time. | `git log --all --oneline --grep="red -"` and the equivalent `green -` command. Equal totals are a traceability indicator, not proof that every individual pair is adjacent. |
|  | M2.3 mutation checks | **11 introduced checks, 10 killed and 1 survived**: the retry-any-`ServerError` mutant. The surviving case led to `extensionBridge.noRetry.test.js`. | Historical project mutation record; use its test as the regression evidence. The mutation report itself must accompany the final PDF if this number is quoted there. |
|  | M2.4 QR-01 in Chrome | **Not yet recorded.** | Node/jsdom timing is not a Chrome measurement. Capture the required 20-run browser median and number of turns before submission. |
| Q3. Did code quality improve across M3? | M3.1 Python lint | Pylint **8.21/10 to 9.26/10**; findings **86 to 36**. | PR #65 (`fix/static-analysis-baseline`), currently open at the time of this snapshot. These are genuine candidate results, but must be rerun after merge/freeze. |
|  | M3.2 static findings and complexity | Ruff **25 to 5** in PR #65. `load_env_file` was refactored from V(G) 11 to A (5) in merged PR #59. The panel validation/staleness refactor is recorded in `cee93d1` -> `7016be7`. | PR #65 remains unmerged; PR #59 is merged. Do not present the PR #65 values as freeze-commit values. |
|  | M3.3 refactored functions | `load_env_file`: 11 to 5. `handleUserSubmit`: duplicated stale condition removed through `#isCurrent`; pure validation extracted. ExtensionBridge constructor result: **not yet remeasured on the freeze commit**. | `docs/sqa/refactor-panel.md`, merged PR #59, and the configured static-analysis rerun remain the authoritative sources. |

## Interpretation

The inspection has the largest known single defect yield: 25 findings in 0.421 KLOC, or 59.38 defects/KLOC. That says a structured review is worth reserving for risk-heavy code such as storage, validation and gateway error mapping. It does **not** establish defects-per-hour, because the actual preparation and meeting times were not recorded. Next time, the team should log those hours at the meeting; without them, claiming that Fagan was the most efficient activity would be fake math in a tiny lab coat.

The two known escaped defects were concurrency/input-validation issues and were caught after implementation by regression tests. That supports the red-green practice visible in history, but it also shows where to point early test design: concurrency schedules and unusual Unicode input need first-class cases, not just happy-path coverage. The equal 93/93 red/green commit counts show unusually strong traceability, while still not proving every pair is perfect.

Coverage and passing tests are useful but not magical force fields. The mutation result matters because a suite with high line coverage still allowed a behaviour-changing “retry any server error” change to survive until a specific negative test was added. The measured improvement therefore is not merely “more tests”; it is better-targeted tests around prohibited behaviour. Final claims must use a rerun from the frozen commit, especially the still-open static-analysis PR and the missing real-Chrome QR-01 measurement.

## Freeze checklist

1. Merge approved PRs, create the freeze tag, and replace the provisional commit references above with that SHA.
2. Re-run the static-analysis commands and paste the raw output beside this document.
3. Add the actual Fagan hours, type/severity distribution, CAPA status and fix commit per finding.
4. Capture the real-Chrome QR-01 20-run median with the number of turns.
5. Record five GitHub Actions runs, including one red-to-green pair, and link their coverage artifacts.
