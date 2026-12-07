# GQM measurement program (SE431)

## Measurement goal

Analyze the **SidePeace verification process** for the purpose of **evaluating** it with respect to **defect-detection effectiveness and code quality**, from the viewpoint of **the development team**, in the context of the **SE423/SE431 M1-M3 project**.

This is an evidence-led snapshot, not a prediction. Values are linked to the commit, PR, or command that produced them. A field marked **not recorded** is deliberately left that way: it must not be replaced with an estimate in the submitted report.

## Questions, measures and collected data

| Question | Metric | Actual data | Source and interpretation boundary |
|---|---|---|---|
| Q1. Which verification activity found defects? | M1.1 defects found by activity | Fagan: **23 open defects** (3 Major, 20 Minor) plus 2 withdrawn entries. Types: error-handling 8, logic 4, concurrency 4, validation 3, naming 3, security 1. PR review: the non-ASCII `isdigit()` defect was reported in review and fixed in PR #35. Automated test/CAPA evidence includes CAPA-01 (concurrent SQLite reads). | `docs/sqa/fagan-checklist.md`; merged PR #35; commit `c7e47fe`. The inspection is the only activity with a complete recorded count; do not compare activities as if their scopes were equal. |
|  | M1.2 inspection defect density | **54.63 open defects/KLOC** = 23 / 0.421 KLOC; **59.38 logged entries/KLOC** if the two withdrawn entries are counted. | 421 inspected lines and the 23/2 disposition are recorded in the checklist. This is a density for the inspection scope, not for the whole codebase. |
|  | M1.3 escaped defects | **2 known escaped issues:** CAPA-01 concurrency reads; non-ASCII digits accepted by `isdigit()`. | Both were caught after the original implementation, then given regression tests. |
|  | M1.4 inspection cost | About **6 preparation inspector-hours**, or **0.26 hours per open defect** (6 / 23). Meeting and rework time: **not recorded**. | Three outside inspectors reported about two hours each. Do not add the planning estimate or guess meeting time. |
| Q2. Is the automated suite strong enough to rely on? | M2.1 basis-path execution | **14/14** current white-box tests passed on 2026-12-06. `GeminiAdapter.generate_response` is Radon **B (8)**. | `backend/tests/test_whitebox_paths.py`; `python -m radon cc backend/services/gemini_adapter.py -s`; run output retained in the work log. |
|  | M2.2 TDD discipline | **93 `red -` commits and 93 `green -` commits** across reachable history at measurement time. | `git log --all --oneline --grep="red -"` and the equivalent `green -` command. Equal totals are a traceability indicator, not proof that every individual pair is adjacent. |
|  | M2.3 mutation checks | **11 introduced checks, 10 killed and 1 survived**: the retry-any-`ServerError` mutant. The surviving case led to `extensionBridge.noRetry.test.js`. | Historical project mutation record; use its test as the regression evidence. The mutation report itself must accompany the final PDF if this number is quoted there. |
|  | M2.4 QR-01 in Chrome | **200 turns: median 30.5 ms, max 45.6 ms** (100 turns: 15.3 / 24.5 ms; 40 turns: 6.1 / 7.4 ms), all under the 50 ms budget, about 0.15 ms per turn. | Measured on 2026-12-07 in Chromium 155 on `gemini.google.com`, in the SidePeace content-script world, with the captured Gemini markup repeated (not a live signed-in chat): `docs/evidence/e2e/panel-robustness.md`, `qr01-timing.json`. The same parse in jsdom under coverage took about 440 ms, so jsdom timings must not be quoted as QR-01 results. |
| Q3. Did code quality improve across M3? | M3.1 Python lint | Pylint **8.23/10 to 9.26/10**; findings **86 to 36**. | Merged PR #65 / commit `d0e4d8c`, reported in `static-analysis-final.md`. These are real post-PR values, but must still be rerun at freeze. |
|  | M3.2 static findings and complexity | Ruff **25 to 5** under the project configuration. `load_env_file` was refactored from V(G) 11 to A (5) in merged PR #59. The panel validation/staleness refactor is recorded in `cee93d1` -> `7016be7`. | PR #65 and PR #59 are merged. Do not present their values as freeze-commit values until the final rerun. |
|  | M3.3 refactored functions | `load_env_file`: 11 to 5. `handleUserSubmit`: duplicated stale condition removed through `#isCurrent`; pure validation extracted. ExtensionBridge constructor result: **not yet remeasured on the freeze commit**. | `docs/sqa/refactor-panel.md`, merged PR #59, and the configured static-analysis rerun remain the authoritative sources. |

## Interpretation

The inspection has the largest known single defect yield: 23 open defects in 0.421 KLOC, or 54.63 open defects/KLOC (59.38/KLOC if the two withdrawn entries are counted). That says a structured review is worth reserving for risk-heavy code such as storage, validation and gateway error mapping. Its preparation yield is about 0.26 recorded inspector-hours per open defect, but it does **not** establish total defects-per-hour because the actual meeting and rework times were not recorded. Next time, the team should log those hours at the meeting; without them, claiming that Fagan was the most efficient activity would be fake math in a tiny lab coat.

The two known escaped defects were concurrency/input-validation issues and were caught after implementation by regression tests. That supports the red-green practice visible in history, but it also shows where to point early test design: concurrency schedules and unusual Unicode input need first-class cases, not just happy-path coverage. The equal 93/93 red/green commit counts show unusually strong traceability, while still not proving every pair is perfect.

Coverage and passing tests are useful but not magical force fields. The mutation result matters because a suite with high line coverage still allowed a behaviour-changing “retry any server error” change to survive until a specific negative test was added. The measured improvement therefore is not merely “more tests”; it is better-targeted tests around prohibited behaviour. Final claims must use a rerun from the frozen commit.

The QR-01 measurement changed how we read our own performance test. In Chromium the 200-turn parse took a median of 30.5 ms, inside the 50 ms budget, while the same parse in jsdom under coverage took about 440 ms on the same laptop. The failures of `performance.test.js` on loaded machines were therefore telling us about jsdom, not about the product. The browser figure also gives a concrete limit: at about 0.15 ms per turn the budget runs out near 330 turns, so a very long chat, not a slow selector, is the real QR-01 risk. Next time the team would measure in the browser first and set the jsdom sentinel from that figure, rather than the other way round.

## Freeze checklist

1. Merge approved PRs, create the freeze tag, and replace the provisional commit references above with that SHA.
2. Re-run the static-analysis commands and paste the raw output beside this document.
3. Add the actual Fagan hours, type/severity distribution, CAPA status and fix commit per finding.
4. ~~Capture the real-Chrome QR-01 20-run median with the number of turns.~~ Done 2026-12-07 in Chromium (M2.4); a signed-in run in branded Chrome would still strengthen it.
5. ~~Record five GitHub Actions runs, including one red-to-green pair, and link their coverage artifacts.~~ Done in `docs/evidence/ci/ci-runs.md` (9 runs, 2 red-to-green pairs); add the freeze-tag run.
