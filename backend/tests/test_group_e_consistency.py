"""Fagan group E (CAPA-11): one default database path and one blank-text rule for /sync and /query."""
import pytest

import settings
from database.sqlite_adapter import SQLiteAdapter
from tests.app_helpers import make_app, make_client


@pytest.fixture
def clean_singleton():
    SQLiteAdapter.reset_instance()
    yield
    SQLiteAdapter.reset_instance()


def test_the_adapter_takes_its_default_database_path_from_settings(tmp_path, monkeypatch, clean_singleton):
    # D-17: the default was written twice (settings.py and sqlite_adapter.py), so the two could drift apart
    monkeypatch.chdir(tmp_path)
    chosen = tmp_path / "from-settings.db"
    monkeypatch.setattr(settings, "DEFAULT_DB_PATH", str(chosen))

    SQLiteAdapter.get_instance()

    assert chosen.exists()


@pytest.mark.parametrize("text", ["   ", "\n\t", " \n "])
async def test_sync_rejects_blank_turn_text_like_query_does(text):
    # D-20: /query refused blank text with a 422, /sync stored it
    async with make_client(make_app()) as client:
        response = await client.post("/sync", json={"session_id": "s1", "turn": {"index": 0, "role": "user", "text": text}})

    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"