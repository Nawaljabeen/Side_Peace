# White-box test design: SessionManager.get_pruned_context and GeminiAdapter error mapping (SE431)

Derived from the built code on `main` at commit `5bdc906`: `backend/database/session_manager.py` and `backend/services/gemini_adapter.py`.
Companion to `whitebox-context-pruner.md`. Tests: `backend/tests/test_whitebox_paths.py` (one named test per basis path).

## Method
1. Draw the control flow graph (nodes = statement blocks and decisions, edges = flow). Drawn in draw.io format (`docs/sqa/cfg/*.drawio`), exported to PNG.
2. Cyclomatic complexity V(G) = E - N + 2 (equals decisions + 1; every `except` clause and every comprehension loop counts as a decision).
3. Cross-check with the `radon cc` tool run on the same files (`pip install radon`; `radon cc -s <files>`).
4. List V(G) independent basis paths and write one named test per path, each traced to a requirement.

| Function | N | E | V(G) = E-N+2 | radon cc | Verdict (threshold about 10) |
|---|---|---|---|---|---|
| `SessionManager.get_pruned_context` | 4 | 3 | 1 | A (1) | no decisions, nothing to refactor |
| `GeminiAdapter.generate_response` | 15 | 21 | 8 | B (8) | below the threshold of 10 |
| `GeminiAdapter._extract_text` | 9 | 11 | 4 | A (4) | fine |
| `ContextPruner.prune` (see other doc) | 5 | 6 | 3 | A (3) | fine |

## 1. SessionManager.get_pruned_context (REQ-F03)
![CFG](cfg/cfg-get-pruned-context.png)

Straight-line code, so one basis path. The "unknown session" case is not a branch here: `storage.get_turns` returns `[]` and the pruner handles it
(covered by `test_session_with_no_turns_gives_the_pruner_an_empty_history` in `test_session_manager.py`).

| Path | Route | Test |
|---|---|---|
| P1 | N0-N1-N2-N3 | `test_wb_get_pruned_context_path1_reads_storage_then_returns_the_pruned_turns` |

## 2. GeminiAdapter.generate_response (REQ-Q02)
![CFG](cfg/cfg-generate-response.png)

| Path | Route | Outcome | Test |
|---|---|---|---|
| P1 | request succeeds; all status decisions are false | answer text returned | `test_wb_generate_response_path1_success_returns_the_text` |
| P2 | `httpx.TimeoutException` / `TimeoutError` handler | `ProviderTimeoutError` | `test_wb_generate_response_path2_timeout_raises_provider_timeout_error` |
| P3 | other `httpx.HTTPError` handler | `ProviderBadResponseError` (could not be reached) | `test_wb_generate_response_path3_other_http_error_raises_provider_bad_response_error` |
| P4 | response status is 429 | `ProviderRateLimitError` | `test_wb_generate_response_path4_status_429_raises_provider_rate_limit_error` |
| P5 | response status is 408 or 504 | `ProviderTimeoutError` | `test_wb_generate_response_path5_provider_timeout_status_raises_provider_timeout_error` |
| P6 | response status is 401 or 403 | `ProviderBadResponseError` (credentials) | `test_wb_generate_response_path6_bad_credentials_raises_provider_bad_response_error` |
| P7 | response status is 404 | `ProviderBadResponseError` (unknown model) | `test_wb_generate_response_path7_unknown_model_raises_provider_bad_response_error` |
| P8 | another 4xx/5xx status | `ProviderBadResponseError` (rejected) | `test_wb_generate_response_path8_other_http_status_raises_provider_bad_response_error` |

## 3. GeminiAdapter._extract_text (REQ-Q02)
![CFG](cfg/cfg-extract-text.png)

| Path | Route | Outcome | Test |
|---|---|---|---|
| P1 | N1-N2(no)-N3(yes)-N4-N3(no)-N5(no)-N8-N9 | joined text returned | `test_wb_extract_text_path1_joins_the_parts_and_returns_the_text` |
| P2 | N1-N2(yes)-N6-N9 | `ProviderBadResponseError` (unexpected shape) | `test_wb_extract_text_path2_unexpected_shape_raises_provider_bad_response_error` |
| P3 | N1-N2(no)-N3(yes)-N4-N3(no)-N5(yes)-N7-N9 | `ProviderBadResponseError` (blank text) | `test_wb_extract_text_path3_blank_text_raises_provider_bad_response_error` |
| P4 | N1-N2(no)-N3(no, loop body never runs)-N5(yes)-N7-N9 | `ProviderBadResponseError` (no parts) | `test_wb_extract_text_path4_zero_parts_raises_provider_bad_response_error` |

## Evidence (run 2026-12-06 on commit `5bdc906` plus the basis-path test update)
- `python -m radon cc backend/services/gemini_adapter.py -s`: `GeminiAdapter.generate_response - B (8)`.
- `python -m pytest backend/tests/test_whitebox_paths.py -v`: **14 passed**. The 408 and 504 values share one independent timeout-status path and are both executed.
- Focused branch coverage (`pytest --cov=services.gemini_adapter --cov=database.session_manager --cov=services.context_pruner --cov-branch`): `gemini_adapter.py` 92% and `session_manager.py` 92%. The uncovered adapter lines are the ownership-only `aclose()` branch, not an error-mapping path. `ContextPruner` is not imported by this focused test file; its basis paths are exercised in `test_context_pruner.py`.
- The existing `test_gemini_adapter.py` and `test_session_manager.py` exercise these behaviours functionally; this file makes the path-to-test mapping explicit and independently checkable.
