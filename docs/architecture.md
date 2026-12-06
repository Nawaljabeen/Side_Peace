# SidePeace — architecture

This describes the system as built and submitted, not as proposed. Where it departs from the Milestone 1
design, the departure is recorded in [`deviations.md`](deviations.md). Requirement IDs refer to the final
RTM.

## 1. The problem the shape solves

A user deep in a Gemini conversation wants to ask something tangential — what a flag does, what a term
means — without putting it in the main chat, where it pollutes the context the main chat depends on.
SidePeace watches the page, mirrors the conversation into its own store, and answers side questions from a
separate panel through a separate API call. **The host page is never written to**, and the side question
never enters the host conversation.

That gives the two constraints everything else follows from: the extension must *read* the page without
touching it, and the side query must travel a path that does not pass through Gemini.

## 2. Components

```
  Gemini page (https://gemini.google.com/* only)
  ┌─────────────────────────────── content script (isolated world) ────────────────────────────────┐
  │  content.js      classic bootstrap; dynamically imports the ES modules below                   │
  │  main.js         startContent(): wires the observer to the relay                               │
  │  domObserver.js  Observer SUBJECT — MutationObserver + debounce, subscribe(), dedupe, reset()  │
  │  turnParser.js   DOM → [{index, role, text}] in page order                                     │
  │  selectors.js    every Gemini selector, ordered, with fallbacks (R-01)                         │
  │  textDebouncer.js  coalesces streamed chunks (QR-01)                                           │
  │  turnRelay.js    Observer SUBSCRIBER — forwards finished turns to the service worker           │
  └────────────────────────────────────────┬───────────────────────────────────────────────────────┘
                                           │  chrome.runtime.sendMessage
  ┌────────────────────────────────────────▼─ service worker (background) ─────────────────────────┐
  │  serviceWorkerSetup.js  registers the listener at top level so a woken worker has it (R-05)    │
  │  messageHandler.js      routes sync-turn / query / health; checks sender; never throws         │
  │  extensionBridge.js     the ONLY place in the extension that calls fetch()                     │
  │  sessionId.js           one session id per Gemini conversation                                 │
  └────────────────────────────────────────┬───────────────────────────────────────────────────────┘
                                           │  HTTP → http://127.0.0.1:8000
  ┌────────────────────────────────────────▼─ FastAPI backend ─────────────────────────────────────┐
  │  server.py       composition root: builds the real GeminiAdapter + SQLiteAdapter and runs      │
  │  main.py         create_app(provider, storage, pruner, *, shutdown_hooks)                      │
  │  api/            health.py · sync.py · query.py · schemas.py · error_handlers.py               │
  │  services/       gemini_adapter.py (Adapter) · llm_provider.py · context_pruner.py             │
  │                  prompt_factory.py · models.py (Turn)                                          │
  │  database/       sqlite_adapter.py (Singleton) · write_queue.py · session_manager.py · base.py │
  └────────────────────────────────────────────────────────────────────────────────────────────────┘

  side panel ── runtimeBridge.js ──► service worker ──► backend
  (sidepanel.js → initSidePanel.js → sidePanelController.js)
```

The side panel never talks to the backend directly. It sends a `chrome.runtime` message to the service
worker, which calls the bridge. One component owns the network, which is what makes the rule
"no raw `fetch` outside the bridge" checkable — and there is a test that enforces it.

## 3. The two flows

**Mirroring a conversation (REQ-F01, REQ-F02).** `MutationObserver` fires as Gemini streams text.
`TextDebouncer` coalesces the burst so the handler runs once the text settles rather than per character
(QR-01 budgets each run under 50 ms). `DOMObserver` re-parses, compares each turn against the last text it
reported for that index, and notifies subscribers only about what changed. `TurnRelay` — an ordinary
subscriber — sends each finished turn to the service worker, which calls `POST /sync`. Re-syncing the same
index replaces that turn, so a retry or a restarted worker is harmless.

**Answering a side question (REQ-F04, REQ-F02).** The panel sends the question to the service worker. The
backend loads the session's turns, `ContextPruner` trims them to the configured turn and token limits,
`PromptFactory` builds one prompt containing that context and the question, and `GeminiAdapter` sends it to
the model. The answer returns to the panel. Nothing is written back to the page, and the side question and
its answer are deliberately **not persisted** — only main-chat turns are.

## 4. Design patterns

Three patterns, each solving a problem that actually arose.

**Singleton — `SQLiteAdapter.get_instance()` / `reset_instance()`.** One object owns the one connection:
WAL, `foreign_keys=ON`, explicit `BEGIN IMMEDIATE`/`COMMIT`, parameterised SQL only, blocking calls in
`asyncio.to_thread`. Asking for a different database file while an instance exists raises `StorageError`.
*Rejected:* a module-level global (no reset hook, so tests share state) and a connection per request (which
produced "database is locked" under concurrent writes).

**Adapter — `GeminiAdapter` implements `AbstractLLMProvider`.** It translates Google's HTTP API and all of
its failure modes into the project's own types: timeouts and 408/504 to `ProviderTimeoutError`, 429 to
`ProviderRateLimitError`, and any other error status, malformed body or empty answer to
`ProviderBadResponseError`. The key travels only in the `x-goog-api-key` header and is hidden from `repr`.
A new provider is a new subclass and no router changes — there is a test asserting exactly that.

**Observer — `DOMObserver` is the Subject, `TurnRelay` a subscriber.** It is not a wrapper over
`MutationObserver`: it owns a subscriber list, `subscribe()` returns an unsubscribe function, it
de-duplicates by index and text, it isolates a subscriber that throws so the others still run, and the
`MutationObserver` factory is injected so tests can fire a thousand events deterministically. It never
writes to the page.

## 5. Concurrency and thread safety

The backend is `async` throughout; SQLite is not. Every write goes through **`WriteQueue`** — one consumer
task, FIFO, started lazily, drained on `stop()` — and **every** use of the connection, read or write, takes
a `threading.Lock`.

The lock is there because the queue alone was not enough. Writes were sequenced, but reads bypassed the
queue and concurrent reads on one shared connection raised `sqlite3.InterfaceError`. A gateway-level test
firing 50 concurrent `/query` calls found it; two adapter-level tests reproduced it; the lock fixed it
(**CAPA-01**). The full reasoning, the rejected alternatives and the deliberately tested failure scenarios
are in [`thread-safety.md`](thread-safety.md).

## 6. Persistence

```sql
sessions(session_id TEXT PRIMARY KEY)
turns(session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
      idx INTEGER NOT NULL CHECK (idx >= 0),
      role TEXT NOT NULL CHECK (role IN ('user','model')),
      text TEXT NOT NULL CHECK (length(text) BETWEEN 1 AND 20000),
      PRIMARY KEY (session_id, idx))
```

The schema is idempotent and safe to run at every start. The composite primary key is what makes
"re-syncing an index replaces that turn" a property of the database rather than of the code, and the
`CHECK` constraints repeat the API contract's limits at the last line of defence.

## 7. Boundaries and error handling

The HTTP contract (`api-contract.md`) is validated at the edge by Pydantic schemas and again in the domain
by `Turn.__post_init__`. Every error response is `{error, message}` — including 404 and 405, and including
FastAPI's 422, whose default `{"detail": ...}` shape is overridden by a custom handler so the extension has
exactly one shape to parse. Messages are fixed and safe: no paths, no SQL, no key, and exception **types**
rather than their text reach the log.

Two broad `except Exception` clauses exist deliberately, both at process boundaries: the queue consumer
forwards any job's error to the caller that submitted it rather than dying and silently stopping every
later write, and the catch-all handler converts anything unexpected into the contract's error shape rather
than leaking a traceback. Both are commented at the site and were declared at the Fagan inspection.

## 8. SOLID in the built system

- **SRP** — debouncer, selectors, parser, observer, relay, bridge and handler are separate files on the
  extension side; queue, adapter, interfaces, routers and settings on the backend side.
- **OCP** — a new provider is a new `AbstractLLMProvider` subclass; a Gemini redesign is an edit to
  `selectors.js` alone, and a fixture with a deliberately changed structure proves the fallbacks work.
- **LSP** — `test_storage_contract.py` runs one contract suite against both `SQLiteAdapter` and
  `InMemoryAdapter`.
- **ISP** — `MessageReader` and `MessageWriter` are separate; read paths depend only on the former.
- **DIP** — `SessionManager` takes an injected storage and a `Pruner` protocol; `create_app` takes its
  collaborators as arguments, with the real wiring only in `server.py`; `DOMObserver` knows only a callback;
  `ExtensionBridge` takes an injected `fetchFn`.

## 9. Security boundary

Content scripts run on `https://gemini.google.com/*` and nowhere else; host permissions are that origin plus
`http://localhost:8000/*` and nothing more (QR-03, REQ-Q03), enforced by an automated manifest test. CORS on
the backend admits only `chrome-extension://[a-p]{32}`. The API key lives only in `backend/.env`, never in
the extension, never in a URL, never in a log. `/query` answers carry `Cache-Control: no-store`. The
extension modules exposed through `web_accessible_resources` are readable only from the Gemini origin and
contain no secrets.

## 10. Running it

```bash
cd backend && pip install -r requirements.txt && python server.py   # 127.0.0.1:8000
cd extension && npm ci && npm test                                  # then load unpacked in chrome://extensions
```

Python 3.12+ is required — `gemini_adapter.py` uses `asyncio.timeout`, which is 3.11+. Run `pytest` from
`backend/`, never the repository root.
