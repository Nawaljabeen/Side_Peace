# Panel refactoring evidence (SE423)

## Smell 1: entry-point module did construction, wiring and I/O

Commit `53f6220` is an Extract-Function/Class refactor: `sidepanel.js` changed from 21 lines of startup DOM wiring and health-check I/O to a two-line delegate to `initSidePanel`. The old entry point could not receive test doubles; the extracted `initSidePanel(bridge, document)` seam is directly covered by `initSidePanel.test.js`, while the controller and messaging seams are covered by `sidePanelController.test.js` and `runtimeBridge.test.js`. `git show 53f6220 --stat` records the 21-line to 2-line extraction. The refactor retained the startup behaviour; both the pre- and post-refactor commits have their recorded green suite results in history.

## Smell 2: `handleUserSubmit` mixed validation, sequencing and rendering

The controller previously repeated `requestId === this.latestRequestId` in three rendering paths and embedded both validation rules in the async orchestration method. Commit `7016be7` extracts the pure `validateQuestion(text)` function and the private `#isCurrent(requestId)` sequencing guard. This makes the validation rule testable independently, removes the repeated condition, and leaves the user-visible outcomes unchanged. The new seam is pinned by commit `cee93d1` (`test(panel): red - pin extracted question validation seam`); the implementation follows in `7016be7`.

Verification: `npx vitest run tests/sidePanelController.test.js --pool=forks --maxWorkers=1 --reporter=verbose` passed **14/14** on 2026-12-06. Run the project coverage command on the freeze commit before copying its percentage into the final PDF; this document deliberately does not invent a percentage.

## Measured before and after (run 2026-12-07)

"Before" is `5bdc906` (the parent of `cee93d1`, checked out in a separate worktree); "after" is `main` at `776d5ef`.

**ESLint complexity**, the command from the handover with the threshold lowered to 1 so every function is listed:
`npx eslint --no-config-lookup --parser-options=ecmaVersion:latest,sourceType:module --rule '{"complexity":["warn",1]}' sidepanel`

| Function in `sidePanelController.js` | Before (`5bdc906`) | After (`776d5ef`) |
|---|---|---|
| `handleUserSubmit` | 7 | **6** |
| `validateQuestion` (extracted) | - | 3 |
| `#isCurrent` (extracted) | - | 1 (not listed: equal to the threshold) |
| `requestId === this.latestRequestId` written out | 3 times | once, in `#isCurrent` |

Neither version breaks the project threshold of 10, so the gain is about structure, not about crossing a limit: the
staleness rule now has one definition, and the validation rule can be tested without a bridge or a DOM. The drop in
`handleUserSubmit` is one point, because the `if (problem)` check replaces the two inline checks it used to make.

**Coverage**: `npx vitest run --coverage --coverage.reportOnFailure` (full extension suite):

| | Before (`5bdc906`) | After (`776d5ef`) |
|---|---|---|
| Tests | 319 (318 passed) | 320 (319 passed) |
| `sidePanelController.js` statements / branches | 100% / 90% (line 35 uncovered) | 100% / 91.66% (line 42 uncovered, the same branch after the move) |
| `sidepanel.js` statements | 0% (line 5) | 0% (line 5) |
| All files statements / branches | 99.22% / 97.85% | 99.23% / 97.87% |

The one failure on both sides is `performance.test.js` on this laptop under coverage instrumentation (jsdom median
about 440 ms against its 75 ms regression threshold). It passes on the CI runners (see `docs/evidence/ci/ci-runs.md`);
QR-01 itself was measured in Chromium (`docs/evidence/e2e/panel-robustness.md`).

**Closing the two uncovered spots** (branch `test/panel-uncovered-branches`, test-only, no production change):
- `4cf8e93` adds a test where the older request fails after a newer one has answered; the old error must not appear.
  This is the false side of `if (this.#isCurrent(requestId))` in the `catch` block (line 42, line 35 before the refactor).
- `9ae3cfc` imports the `sidepanel.js` entry point with a stubbed `chrome.runtime` and the real `sidepanel.html` markup
  and checks the health message goes out and the status reads "Server: connected".

With them, `npx vitest run tests/sidePanelController.test.js tests/sidepanelEntry.test.js tests/initSidePanel.test.js tests/runtimeBridge.test.js --coverage --coverage.include='sidepanel/**/*.js'`
reports **29 passed** and **100% statements (65/65), 100% branches (28/28)** for the four panel files.
