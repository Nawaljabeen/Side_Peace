"""White-box basis-path tests (SE431). One named test per basis path of each function.

Paths are derived from the control flow graphs in docs/sqa/whitebox-session-gemini.md and
docs/sqa/whitebox-load-env-file.md, drawn from the code on main (radon cc: get_pruned_context V(G)=1,
generate_response V(G)=8, _extract_text V(G)=4, load_env_file V(G)=5).
Requirements: REQ-F02 (settings), REQ-F03 (session history), REQ-Q02 (provider failures become typed errors).
"""
import httpx
import pytest

from database.memory_adapter import InMemoryAdapter
from database.session_manager import SessionManager
from errors import ConfigError, ProviderBadResponseError, ProviderRateLimitError, ProviderTimeoutError
from services.gemini_adapter import GeminiAdapter
from services.models import Turn
from settings import load_env_file


def adapter_with(handler) -> GeminiAdapter:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return GeminiAdapter(api_key="k", model="m", client=client)


def ok_body(*texts: str) -> dict:
    return {"candidates": [{"content": {"parts": [{"text": t} for t in texts]}}]}


# ---- SessionManager.get_pruned_context: V(G) = 1, a single basis path -------------------------------------

class RecordingPruner:
    def __init__(self) -> None:
        self.received: list[list[Turn]] = []

    def prune(self, turns: list[Turn]) -> list[Turn]:
        self.received.append(list(turns))
        return turns[-1:]


async def test_wb_get_pruned_context_path1_reads_storage_then_returns_the_pruned_turns():
    """P1: N1 get_turns -> N2 prune -> return (no decisions)."""
    storage = InMemoryAdapter()
    await storage.add_turn("s", Turn(0, "user", "a"))
    await storage.add_turn("s", Turn(1, "model", "b"))
    pruner = RecordingPruner()

    result = await SessionManager(storage, pruner).get_pruned_context("s")

    assert pruner.received == [[Turn(0, "user", "a"), Turn(1, "model", "b")]]
    assert result == [Turn(1, "model", "b")]


# ---- GeminiAdapter.generate_response: V(G) = 8 ------------------------------------------------------------

async def test_wb_generate_response_path1_success_returns_the_text():
    """P1: N1 -> D1(no) -> D2(no) -> D3(no) -> D4(no) -> N10 extract -> return."""
    adapter = adapter_with(lambda request: httpx.Response(200, json=ok_body("hello")))
    assert await adapter.generate_response("hi") == "hello"


async def test_wb_generate_response_path2_timeout_raises_provider_timeout_error():
    """P2: D1 yes -> N6 raise ProviderTimeoutError."""
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(ProviderTimeoutError):
        await adapter_with(handler).generate_response("hi")


async def test_wb_generate_response_path3_other_http_error_raises_provider_bad_response_error():
    """P3: D1 no -> D2 yes -> N7 raise ProviderBadResponseError (provider could not be reached)."""
    def handler(request):
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ProviderBadResponseError, match="could not be reached"):
        await adapter_with(handler).generate_response("hi")


async def test_wb_generate_response_path4_status_429_raises_provider_rate_limit_error():
    """P4: D1 no -> D2 no -> D3 yes -> N8 raise ProviderRateLimitError."""
    with pytest.raises(ProviderRateLimitError):
        await adapter_with(lambda request: httpx.Response(429)).generate_response("hi")


@pytest.mark.parametrize("status", [408, 504])
async def test_wb_generate_response_path5_provider_timeout_status_raises_provider_timeout_error(status: int):
    """P5: prior decisions no -> timeout-status decision yes -> ProviderTimeoutError."""
    with pytest.raises(ProviderTimeoutError, match="timed out"):
        await adapter_with(lambda request: httpx.Response(status)).generate_response("hi")


async def test_wb_generate_response_path6_bad_credentials_raises_provider_bad_response_error():
    """P6: prior decisions no -> credentials-status decision yes -> rejected error."""
    with pytest.raises(ProviderBadResponseError, match="rejected"):
        await adapter_with(lambda request: httpx.Response(401)).generate_response("hi")


async def test_wb_generate_response_path7_unknown_model_raises_provider_bad_response_error():
    """P7: prior decisions no -> credentials no -> 404 decision yes -> rejected error."""
    with pytest.raises(ProviderBadResponseError, match="rejected"):
        await adapter_with(lambda request: httpx.Response(404)).generate_response("hi")


async def test_wb_generate_response_path8_other_http_status_raises_provider_bad_response_error():
    """P8: all specific-status decisions no -> generic HTTP error decision yes -> rejected error."""
    with pytest.raises(ProviderBadResponseError, match="rejected"):
        await adapter_with(lambda request: httpx.Response(500)).generate_response("hi")


# ---- GeminiAdapter._extract_text: V(G) = 4 ----------------------------------------------------------------

def test_wb_extract_text_path1_joins_the_parts_and_returns_the_text():
    """P1: N1 -> D1(no) -> D2(yes) -> B -> D2(no) -> D3(no) -> return."""
    assert GeminiAdapter._extract_text(httpx.Response(200, json=ok_body("a", "b"))) == "ab"


def test_wb_extract_text_path2_unexpected_shape_raises_provider_bad_response_error():
    """P2: D1 yes (KeyError/IndexError/ValueError/TypeError/AttributeError) -> raise (shape)."""
    with pytest.raises(ProviderBadResponseError, match="unexpected shape"):
        GeminiAdapter._extract_text(httpx.Response(200, json={"candidates": []}))


def test_wb_extract_text_path3_blank_text_raises_provider_bad_response_error():
    """P3: D1 no -> D2 yes -> B -> D2 no -> D3 yes -> raise (empty answer)."""
    with pytest.raises(ProviderBadResponseError, match="empty answer"):
        GeminiAdapter._extract_text(httpx.Response(200, json=ok_body("   ")))


def test_wb_extract_text_path4_zero_parts_raises_provider_bad_response_error():
    """P4: D1 no -> D2 no (loop body never runs) -> D3 yes -> raise (empty answer)."""
    with pytest.raises(ProviderBadResponseError, match="empty answer"):
        GeminiAdapter._extract_text(httpx.Response(200, json={"candidates": [{"content": {"parts": []}}]}))


# ---- settings.load_env_file: V(G) = 5 (after the refactor in 1a778c5) ----------------------------------------
# CFG: docs/sqa/cfg/cfg-load-env-file-after.png. Decisions: N2 FileNotFoundError, N4 other OSError,
# N7 loop "another line", N10 "parsed is not None".


def test_wb_load_env_file_path1_missing_file_returns_an_empty_dict(tmp_path):
    """P1: N1-N2(yes)-N3-EXIT."""
    assert load_env_file(tmp_path / "no-such.env") == {}


def test_wb_load_env_file_path2_unreadable_path_raises_config_error(tmp_path):
    """P2: N1-N2(no)-N4(yes)-N5-EXIT. A directory is not a FileNotFoundError but is an OSError."""
    with pytest.raises(ConfigError, match="could not be read"):
        load_env_file(tmp_path)


def test_wb_load_env_file_path3_empty_file_skips_the_loop_and_returns_an_empty_dict(tmp_path):
    """P3: N1-N2(no)-N4(no)-N6-N7(no)-N8-EXIT. The loop body never runs."""
    env = tmp_path / ".env"
    env.write_text("", encoding="utf-8")
    assert load_env_file(env) == {}


def test_wb_load_env_file_path4_valid_line_is_stored(tmp_path):
    """P4: ...-N7(yes)-N9-N10(yes)-N11-N7(no)-N8-EXIT."""
    env = tmp_path / ".env"
    env.write_text("GEMINI_MODEL=m\n", encoding="utf-8")
    assert load_env_file(env) == {"GEMINI_MODEL": "m"}


def test_wb_load_env_file_path5_comment_line_is_skipped(tmp_path):
    """P5: ...-N7(yes)-N9-N10(no)-N7(no)-N8-EXIT."""
    env = tmp_path / ".env"
    env.write_text("# a comment\n", encoding="utf-8")
    assert load_env_file(env) == {}
