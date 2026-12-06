# Deviations from the Milestone 1 design

The Milestone 1 documents were deliberately **not rewritten** as the system was built (team decision
DEC-03). Where the implementation departs from what M1 proposed, the departure is recorded here with its
reason, so the M1 submission, this repository and the M3 documents can be read together without one
silently contradicting another.

Each row states what M1 said, what the built system does, and why. Nothing here is a defect: these are
design decisions taken with the code in front of us, which is information M1 did not have.

| # | M1 said | The built system does | Why | Evidence |
|---|---|---|---|---|
| DV-01 | Jest for the frontend suite (the RTM said "Jest/Vitest") | **Vitest** with jsdom | ES modules and jsdom work with far less configuration under Vitest, and M1 was internally inconsistent about which framework applied | `extension/vitest.config.js`; 319 tests |
| DV-02 | `LLMClient`, `LLMProvider` and `AbstractLLMProvider` used interchangeably | **`AbstractLLMProvider`** everywhere | One name for one abstraction; three names for it in M1 was an editing artefact, not a design | `backend/services/llm_provider.py` |
| DV-03 | A centralised queue was promised (QR-05, REQ-Q05, R-04) but appeared in no class in the M1 diagram | **`WriteQueue`** is a real class: single consumer task, FIFO, lazy start, drains on `stop()`, restartable | A concurrency strategy that exists only in prose cannot be reviewed, tested or inspected | `backend/database/write_queue.py`, `test_write_queue.py` |
| DV-04 | Module ownership distributed differently | Nawal — DOM engine and extension bridge; Nazaar — storage and gateway; Ammar — side panel, pruner, prompt factory, CI | Load balance once the real size of each module was known | Repository history |
| DV-05 | Content scripts on Gemini **and** ChatGPT | **Gemini only** | Least privilege (QR-03). A second host doubles the DOM surface to track for no additional marks; ChatGPT remains a stated future extension | `manifest.json`: `matches` is `https://gemini.google.com/*` only |
| DV-06 | The placement of `ExtensionBridge` was unspecified | It lives in the **service worker**; the content script only relays turns over `chrome.runtime` messaging | Manifest V3 blocks a content script's `fetch` to `localhost` (private-network access), so the HTTP call must originate in the service worker | `background/extensionBridge.js`, `content/turnRelay.js` |
| DV-07 | CI owned by Ammar | The Wave 0 CI workflow was written by Nazaar; Ammar owns it from Wave 1 onward | Availability at the start of the build | `.github/workflows/ci.yml` |
| DV-08 | The course guide's `generate_response(prompt, history)` | **`generate_response(prompt)`** — prompt only | `PromptFactory` already embeds the context in the prompt. Passing history separately would send it twice and make the provider responsible for assembling something it does not own | `backend/services/llm_provider.py`, `prompt_factory.py` |
| DV-09 | The write queue alone would give thread safety | The queue **plus a connection lock** on every read and every write transaction | The queue sequenced writes but reads bypassed it, and concurrent reads on one shared connection raised `sqlite3.InterfaceError`. Found by a gateway-level 50-concurrent-`/query` test, reproduced at adapter level, corrected under **CAPA-01** | `backend/database/sqlite_adapter.py`, `test_concurrency.py`, `docs/thread-safety.md` |
| DV-10 | The M1 class diagram gave `DOMObserver` only `startObserving()` and `parseLatestTurn()`, with no subscriber API | `DOMObserver` is a full Observer **Subject**: `subscribe()` returning an unsubscribe function, plus `stopObserving()`, `scan()`, `reset()` and `isObserving`. Selector lists and parsing moved into `selectors.js` and `turnParser.js` | A Subject needs a subscriber list to be the Observer pattern rather than a wrapper over `MutationObserver`; R-01 needs every selector in one file with fallbacks; and Gemini replaces the conversation without a page reload, which is what `reset()` handles | `content/domObserver.js`, `selectors.js`, `turnParser.js`, `turnRelay.js` |
| DV-11 | A single `ExtensionBridge` class, owned by Nawal | Built by **Nawal**, and split across six modules: `extensionBridge`, `messageHandler`, `serviceWorkerSetup` and `sessionId` in the service worker, `turnRelay` and `main` in the content script. The side panel reaches the bridge only through `chrome.runtime` messages via `runtimeBridge.js` | The MV3 split in DV-06 forces the responsibilities apart: one object may call the network, another must route messages and check the sender, another must register listeners at top level so a woken worker still has them (R-05). An earlier draft of this card was started on a separate branch by Ammar and closed unmerged; the work in `main` is Nawal's | `background/`, `content/`, `sidepanel/runtimeBridge.js` |
| DV-12 | The M2 plan had Ammar as Fagan **Moderator** | The inspection ran with **Nawal as Moderator**, Ammar as Reader and Nazaar as Author, with an inspector from another team | Role availability on the day. The rotation requirement is still met: each member has now led at least one quality deliverable — Nawal static analysis, Nazaar V&V/RTM/risk, Ammar white-box design | `docs/sqa/fagan-*.md` |
| DV-13 | No project-wide lint configuration was specified | Python tool limits are configured once in **`backend/pyproject.toml`** (line length 120, rule set `E,F,W,I,B,BLE,C4,UP`) | Without a configured standard the tools measured against their own defaults, and findings changed depending on which directory the analysis was run from. A quality gate whose result depends on the operator is not a gate | `backend/pyproject.toml`, `docs/sqa/static-analysis-final.md` |

## Deviations considered and rejected

Recorded so the reasoning survives the milestone:

- **Bundling the extension** so content scripts could import ES modules directly. Rejected: a build step
  adds tooling and a CI failure mode for a problem a six-line dynamic-import bootstrap solves, and the
  modules can stay restricted to the Gemini origin in `web_accessible_resources`.
- **A database connection per request** instead of the Singleton. Rejected: it produced "database is
  locked" under concurrent writes.
- **A module-level global** instead of `SQLiteAdapter.get_instance()`. Rejected: no reset hook, so tests
  would share state.
- **Storing side-query questions and answers.** Rejected for M2 and M3: only main-chat turns are
  persisted. The side panel's isolation is the product's point, and persisting its content would widen the
  data the extension holds for no requirement.
