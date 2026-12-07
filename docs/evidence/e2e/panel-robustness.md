# Panel robustness and QR-01 timing (M3, SE423 concurrency and robustness; SE431 GQM M2.4)

Run on 2026-12-07 against `main` at `776d5ef` (the code is the same as on the branch that adds this file).
These are real runs, not mock-ups. Read the setup notes before quoting them.

## Setup and honest limits

- **Browser:** Playwright's Chromium 155 (`Chrome/155.0.0.0`) with the **real unpacked `extension/`** loaded
  (`--load-extension`). Branded Chrome no longer accepts `--load-extension`, so an automated run has to use Chromium.
- **Backend:** the real `backend/server.py` with the real `GeminiAdapter` and the key from `backend/.env`. The
  database went to a scratch file (`SIDEPEACE_DB_PATH`). The key does not appear in the captured log; that was checked.
- **Page:** `https://gemini.google.com/app`, **signed out** (Google blocks sign-in in an automated browser).
  The side question therefore has no chat context; the context path is shown in `docs/evidence/live-gemini-m3-200.png`.
- **Panel:** the real side panel cannot be opened without clicking the toolbar icon, so the same
  `sidepanel/sidepanel.html` was opened in its own extension popup window. The Gemini window was focused before each
  question, so the service worker's "active Gemini tab" lookup is the same as with the docked panel.
- **Scripts:** `scripts/panel-failures.mjs` and `scripts/qr01-timing.mjs` (paths in them are for the machine they
  ran on). The server output of the whole failure run, with a marker line before each step, is `e2e-04-10-server-log.txt`.

## Failure scenarios (handover section 6.3)

| # | Injected | What the user saw | Server evidence | Automated test that covers it |
|---|---|---|---|---|
| 1 | Backend **not running** when the panel opens | `Server: not running (answers need the backend)` ([e2e-04](e2e-04-backend-down-startup.png)); asking shows "Could not reach the SidePeace server. Please try again." and the Ask button stays enabled ([e2e-05](e2e-05-backend-down-ask.png)) | no server process | `initSidePanel.test.js` "shows 'not running' when the backend cannot be reached"; `extensionBridge.errors.test.js` "is a NetworkError that keeps the original failure..." |
| 2 | Backend **stopped mid-session**, then restarted, **no panel reload** between the three questions | real answer ([e2e-06](e2e-06-midsession-1-answer.png)) -> same friendly error, button enabled ([e2e-07](e2e-07-midsession-2-server-stopped.png)) -> real answer again ([e2e-08](e2e-08-midsession-3-recovered.png)) | `POST /query 200`, process killed, restarted, `POST /query 200` | `extensionBridge.timeout.test.js` (dropped connection is a `NetworkError`); `sidePanelController.test.js` "shows a friendly message when the bridge rejects and does not throw" |
| 3 | **Provider failure**: server started with `GEMINI_MODEL=sidepeace-no-such-model`, so the real Gemini API answers 404 | readable message, no stack trace, button enabled ([e2e-10](e2e-10-provider-failure.png)) | `generativelanguage... 404 Not Found`, `ERROR sidepeace gemini does not know the model (status 404)`, `WARNING sidepeace provider_bad_response`, `POST /query 502 Bad Gateway` | backend `test_query_route.py` (502 `provider_bad_response`), `test_whitebox_paths.py` path 7 (404); extension `extensionBridge.errors.test.js` table row `[502, "provider_bad_response"]` |
| 4 | **Over-length** question, 2001 characters | "Question is too long (max 2000 characters)." ([e2e-09](e2e-09-over-length.png)) | **no** `POST /query` between the OVER-LENGTH marker and the next STOP in the log: nothing was sent | `sidePanelController.test.js` "rejects input longer than the limit without calling the bridge" |

### Findings from this run (reported, not fixed before the freeze)

1. **The panel shows one message for every failure.** In scenario 3 the server *was* reached and returned a typed
   502 `provider_bad_response`, but the panel still says "Could not reach the SidePeace server". The typed error
   reaches `SidePanelController` (`runtimeBridge.js` rebuilds it with `fromErrorPayload`), and the controller
   throws the detail away in its `catch`. The behaviour is graceful (no crash, no frozen button, no stack trace) but
   the wording is wrong for provider and validation failures. A follow-up would map `error.code` to a message.
2. **The status line is only checked at start-up.** After the server was stopped (e2e-07) the status still read
   "Server: connected", because `initSidePanel` checks health once. The error message under the button is correct.
   A follow-up would re-check health after a `NetworkError`.

## QR-01 handler budget in Chromium (GQM M2.4)

The handover section 7 snippet, unchanged apart from being wrapped in an `async` function, was run with CDP
`Runtime.evaluate` in the **SidePeace content-script (isolated) world**. That is the same world the DevTools console
uses when its context dropdown is switched to SidePeace. The page was the real `gemini.google.com/app` with the
project's captured Gemini markup (`extension/tests/fixtures/gemini-conversation.html`, 4 turns) inserted N times.
The turns are therefore real Gemini markup, but they are **not** a live signed-in conversation. 20 runs per size,
median = sorted run 10 (as in the snippet). Raw values: `qr01-timing.json`; screenshot: [e2e-03](e2e-03-qr01-timing.png).

| Turns on the page | Median (ms) | Max (ms) | QR-01 (< 50 ms) |
|---:|---:|---:|---|
| 4 | 0.9 | 1.4 | met |
| 40 | 6.1 | 7.4 | met |
| 100 | 15.3 | 24.5 | met |
| 200 | 30.5 | 45.6 | met, with 4.4 ms to spare on the worst run |

The parse cost grows linearly, about 0.15 ms per turn, so a chat of roughly 330 turns would reach the 50 ms median
on this laptop. For comparison, the same 200-turn parse in jsdom under coverage instrumentation took a median of about
440 ms on the same laptop. That is why the jsdom number in `performance.test.js` is only a regression sentinel and is
not the QR-01 acceptance measurement.
