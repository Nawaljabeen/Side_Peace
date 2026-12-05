"""Start-up settings: environment variables first, then a .env file, then defaults.

The Gemini API key is only ever read here. It is hidden from repr() so it cannot leak into
logs or tracebacks by accident, and the errors in this file never contain a value.
"""
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from errors import ConfigError

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_DB_PATH = "sidepeace.db"
DEFAULT_MAX_CONTEXT_TURNS = 20
DEFAULT_MAX_CONTEXT_TOKENS = 6000


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = field(repr=False)
    gemini_model: str
    db_path: str
    max_context_turns: int
    max_context_tokens: int


def _strip_quotes(value: str) -> str:
    """Remove one matching pair of surrounding quotes; anything else is returned unchanged."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _parse_env_line(line: str) -> tuple[str, str] | None:
    """KEY=VALUE gives (name, value); blank, comment and malformed lines give None."""
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        return None
    name, _, value = line.partition("=")
    name = name.strip()
    return (name, _strip_quotes(value.strip())) if name else None


def load_env_file(path: Path) -> dict[str, str]:
    """Read KEY=VALUE lines. Comments, blank lines and malformed lines are skipped."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise ConfigError("the .env file could not be read") from exc

    values: dict[str, str] = {}
    for line in text.splitlines():
        parsed = _parse_env_line(line)
        if parsed is not None:
            values[parsed[0]] = parsed[1]
    return values

def _positive_int(values: Mapping[str, str], name: str, default: int) -> int:
    if name not in values:
        return default
    raw = values[name].strip()
    if not (raw.isascii() and raw.isdigit()) or int(raw) <= 0:
        raise ConfigError(f"{name} must be a whole number greater than 0")
    return int(raw)


_MODEL_NAME = re.compile(r"^[A-Za-z0-9._-]+$")
def load_settings(environ: Mapping[str, str] | None = None, env_file: Path | None = None) -> Settings:
    """Build Settings. Real environment variables win over the .env file."""
    values = dict(load_env_file(env_file)) if env_file is not None else {}
    values.update(os.environ if environ is None else environ)

    api_key = values.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ConfigError("GEMINI_API_KEY is not set. Put it in backend/.env (see backend/.env.example).")

    model = values.get("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL
    if not _MODEL_NAME.fullmatch(model):
        raise ConfigError("GEMINI_MODEL must be a plain model name such as gemini-3.5-flash-lite (no slash or spaces)")

    return Settings(
        gemini_api_key=api_key,
        gemini_model=model,
        db_path=values.get("SIDEPEACE_DB_PATH", "").strip() or DEFAULT_DB_PATH,
        max_context_turns=_positive_int(values, "MAX_CONTEXT_TURNS", DEFAULT_MAX_CONTEXT_TURNS),
        max_context_tokens=_positive_int(values, "MAX_CONTEXT_TOKENS", DEFAULT_MAX_CONTEXT_TOKENS),
    )
