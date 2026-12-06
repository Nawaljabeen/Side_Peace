# Panel refactoring evidence (SE423)

## Smell 1: entry-point module did construction, wiring and I/O

Commit `53f6220` is an Extract-Function/Class refactor: `sidepanel.js` changed from 21 lines of startup DOM wiring and health-check I/O to a two-line delegate to `initSidePanel`. The old entry point could not receive test doubles; the extracted `initSidePanel(bridge, document)` seam is directly covered by `initSidePanel.test.js`, while the controller and messaging seams are covered by `sidePanelController.test.js` and `runtimeBridge.test.js`. `git show 53f6220 --stat` records the 21-line to 2-line extraction. The refactor retained the startup behaviour; both the pre- and post-refactor commits have their recorded green suite results in history.

## Smell 2: `handleUserSubmit` mixed validation, sequencing and rendering

The controller previously repeated `requestId === this.latestRequestId` in three rendering paths and embedded both validation rules in the async orchestration method. Commit `7016be7` extracts the pure `validateQuestion(text)` function and the private `#isCurrent(requestId)` sequencing guard. This makes the validation rule testable independently, removes the repeated condition, and leaves the user-visible outcomes unchanged. The new seam is pinned by commit `cee93d1` (`test(panel): red - pin extracted question validation seam`); the implementation follows in `7016be7`.

Verification: `npx vitest run tests/sidePanelController.test.js --pool=forks --maxWorkers=1 --reporter=verbose` passed **14/14** on 2026-12-06. Run the project coverage command on the freeze commit before copying its percentage into the final PDF; this document deliberately does not invent a percentage.
