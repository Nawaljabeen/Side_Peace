"""Fagan group C (CAPA-09): details of the error responses and of what is logged about them."""
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.error_handlers import register_error_handlers
from errors import StorageError
from tests.app_helpers import make_app, make_client

SECRET_DETAIL = "C:\\secret\\sidepeace.db SELECT * FROM turns API_KEY=abc123"


def _failing_client() -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    async def storage():
        raise StorageError(SECRET_DETAIL)

    async def boom():
        raise RuntimeError("bug")

    app.add_api_route("/storage", storage)
    app.add_api_route("/boom", boom)
    return TestClient(app, raise_server_exceptions=False)


async def test_a_405_names_the_allowed_methods_in_the_allow_header():
    # D-05: RFC 9110 requires an Allow header on a 405 response
    async with make_client(make_app()) as client:
        response = await client.get("/sync")

    assert response.status_code == 405
    assert response.headers["allow"] == "POST"


def test_a_logged_expected_error_has_its_type_but_none_of_its_text(caplog):
    # D-07 and D-08: the exception text can hold paths, SQL or keys, so only the type is logged
    with caplog.at_level(logging.WARNING, logger="sidepeace"):
        _failing_client().get("/storage")

    assert "StorageError" in caplog.text
    assert "/storage" in caplog.text
    assert "API_KEY" not in caplog.text
    assert "secret" not in caplog.text
    assert "SELECT" not in caplog.text


@pytest.mark.parametrize(
    "method, path, body, status",
    [
        ("GET", "/nowhere", None, 404),
        ("GET", "/sync", None, 405),
        ("POST", "/sync", {}, 422),
    ],
)
async def test_every_error_response_is_marked_no_store(method, path, body, status):
    # D-24: a browser must not cache an error as if it were an answer
    async with make_client(make_app()) as client:
        response = await client.request(method, path, json=body)

    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"


def test_an_unexpected_500_is_marked_no_store():
    response = _failing_client().get("/boom")

    assert response.status_code == 500
    assert response.headers["cache-control"] == "no-store"
