# Ammar viva and live-demo preparation (M3)

Short, evidence-based answers for Ammar's construction and SQA questions.  These are prompts for
the live assessment, not claims that replace the reports or test evidence.

## 1. Why does `ContextPruner` drop the oldest turns first instead of summarising them?

The project deliberately keeps the pruner deterministic and loss-minimising.  Removing the oldest
turn first preserves the most recent context, which is normally the most relevant to a side question.
Summarisation would introduce a second model call, latency, cost, and a new source of hallucination;
that is out of scope for a localhost teaching prototype.  The exact ordering and boundary behaviour
are covered by `test_context_pruner.py` and the CFG/basis-path evidence in
`whitebox-context-pruner.md`.

## 2. Why is `PromptFactory` not one of the three required GoF patterns?

It is a static simple factory: it centralises prompt construction and validation, but does not create
a family of interchangeable product objects.  Calling it a GoF Factory Method would be inaccurate.
The actual creational pattern is `SQLiteAdapter`'s Singleton; the structural pattern is the
`GeminiAdapter` behind `AbstractLLMProvider`; and the behavioural pattern is `DOMObserver` with
subscribers such as `TurnRelay`.

## 3. How is cyclomatic complexity calculated, and why does the Gemini adapter have V(G) = 8?

For a single connected control-flow graph, V(G) is `E - N + 2`, where E is edges and N is nodes.
The final `GeminiAdapter.generate_response` graph has eight independent paths once the timeout
mapping, diagnostic status branches, and response/body failure handling are counted.  This was
cross-checked against `radon cc`, which reports B (8), and has one named test per basis path in
`backend/tests/test_whitebox_paths.py`.  See `whitebox-session-gemini.md` and
`cfg/cfg-generate-response.*`.

## 4. What does the Fagan defect density tell the team?

The inspection recorded 23 open findings across 421 inspected lines: 54.63 open defects/KLOC
(or 59.38 logged findings/KLOC including the two withdrawn items).  It is a small, targeted
inspection sample, not a prediction for every line of the product.  Its practical value is the
pattern: error handling, concurrency, validation, and logic made up most findings, so those areas
deserved focused rework and regression tests.  The source log and status caveats are in
`fagan-checklist.md`; the interpretation is in `gqm.md`.

## 5. What did GQM change beyond collecting coverage percentages?

It made the team ask whether an activity caught meaningful defects, not just whether it produced a
large number.  The surviving retry mutant shows why high coverage is not enough: a behaviour change
survived until a targeted negative test was added.  The program also makes the missing QR-01
real-Chrome timing explicit instead of substituting a jsdom result.  That gap must be measured and
reported honestly before submission.

## 6. Explain the panel refactor and why it was behaviour-preserving.

`SidePanelController.handleUserSubmit` mixed validation, request sequencing, bridge access, and
rendering.  The M3 refactor extracted pure `validateQuestion()` and private `#isCurrent()` while
preserving the public behaviour.  The history includes a red test commit followed by the refactor,
and focused panel tests passed.  `refactor-panel.md` records the smell, before/after structure, and
test evidence.

## 7. Why does CI use two thresholds in the panel performance test?

QR-01 remains an under-50-ms real-Chrome target.  The test runner's jsdom wall-clock environment is
not Chrome and is noisier, so its regression guard uses a median-based tolerance rather than
pretending it is a real-browser measurement.  The CI evidence captures the flake and its
red-to-green resolution.  A real Chrome 20-run median remains a required final measurement.

## Live-demo flow

1. Check out `m3-baseline` after it is created; start the backend with `python server.py`.
2. Open `/health`, load the unpacked extension, and show a Gemini conversation syncing.
3. Ask a side question and show the answer without changing the main Gemini chat.
4. Stop the backend, ask again, show the friendly error, restart it, and show recovery.
5. Point to the test/CI evidence rather than claiming unrecorded behaviour.

## Evidence limits to state plainly

- The current live gateway capture proves `/health`, `/sync`, Gemini, and `/query` returned 200;
  it does not replace side-panel failure screenshots.
- Real Chrome QR-01 timing, provider-failure panel display, and stop/restart recovery evidence must
  be captured before the final submission.
- The consolidated team AI usage log requires the external team rows; do not invent them.
