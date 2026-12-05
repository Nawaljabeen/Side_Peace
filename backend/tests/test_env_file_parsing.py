from pathlib import Path

import pytest

from settings import load_env_file


def _load(tmp_path: Path, text: str) -> dict[str, str]:
    env_file = tmp_path / ".env"
    env_file.write_text(text, encoding="utf-8")
    return load_env_file(env_file)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("A=1", {"A": "1"}),
        ("A=\"x y\"", {"A": "x y"}),
        ("A='x y'", {"A": "x y"}),
        ("A=\"\"", {"A": ""}),
        ("A='a\"b'", {"A": "a\"b"}),
        ("A=\"abc'", {"A": "\"abc'"}),
        ("A=\"", {"A": "\""}),
        ("A=", {"A": ""}),
        ("  A  =  1  ", {"A": "1"}),
        ("A=b=c", {"A": "b=c"}),
        ("A=1 # not a comment", {"A": "1 # not a comment"}),
        ("A=1\nA=2", {"A": "2"}),
    ],
)
def test_values_are_parsed_as_before(tmp_path, text, expected):
    assert _load(tmp_path, text) == expected


@pytest.mark.parametrize(
    "text",
    ["", "\n\n", "# comment", "   # indented comment=1", "no equals sign", "=value", "   =value", " = "],
)
def test_comments_blank_and_malformed_lines_are_skipped(tmp_path, text):
    assert _load(tmp_path, text) == {}


def test_a_mixed_file_keeps_only_the_valid_lines(tmp_path):
    text = "# header\nGEMINI_API_KEY='k'\n\nbad line\nGEMINI_MODEL = m\n=x\n"
    assert _load(tmp_path, text) == {"GEMINI_API_KEY": "k", "GEMINI_MODEL": "m"}