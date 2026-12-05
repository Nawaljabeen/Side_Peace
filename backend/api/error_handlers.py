"""Turns every failure into the contract's error body: {"error": code, "message": safe text} (REQ-Q02, REQ-Q08).

Messages are fixed strings. They never contain stack traces, paths, SQL, submitted values
or API keys; the details go to the log instead.
"""
import logging
import re

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from errors import (
    ProviderBadResponseError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    StorageError,
)

logger = logging.getLogger("sidepeace")

# exception type -> (HTTP status, machine code, safe message)
_KNOWN_ERRORS = {
    StorageError: (500, "storage_error", "Could not save or load your data. Please try again."),
    ProviderTimeoutError: (504, "provider_timeout", "The AI service took too long. Please try again."),
    ProviderRateLimitError: (429, "provider_rate_limit", "The AI service is busy. Please try again in a moment."),
    ProviderBadResponseError: (
        502,
        "provider_bad_response",
        "The AI service gave an unusable answer. Please try again.",
    ),
}


# routing failures raised by the framework itself: HTTP status -> (machine code, safe message)
_HTTP_ERRORS = {
    404: ("not_found", "That address does not exist."),
    405: ("method_not_allowed", "That method is not allowed here."),
}


def _error_response(status: int, code: str, message: str, headers: dict[str, str] | None = None) -> JSONResponse:
    # An error is never an answer, so it must not be cached (the success path of /query is no-store too).
    return JSONResponse(
        status_code=status,
        content={"error": code, "message": message},
        headers={**(headers or {}), "Cache-Control": "no-store"},
    )


def _validation_message(exc: RequestValidationError) -> str:
    first = exc.errors()[0]  # FastAPI raises this error only when at least one check failed
    field = ".".join(str(part) for part in first["loc"] if part != "body")
    return f"{field}: {first['msg']}" if field else str(first["msg"])


def register_error_handlers(app: FastAPI, allowed_origin_regex: str | None = None) -> None:
    origin_pattern = re.compile(allowed_origin_regex) if allowed_origin_regex else None
    @app.exception_handler(RequestValidationError)
    async def on_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        logger.info("validation error path=%s", request.url.path)
        return _error_response(422, "validation_error", _validation_message(exc))

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code, message = _HTTP_ERRORS.get(exc.status_code, ("http_error", "The request could not be handled."))
        # keep the framework's own headers, e.g. Allow on a 405
        return _error_response(exc.status_code, code, message, exc.headers)

    def make_handler(status: int, code: str, message: str):
        async def handler(request: Request, exc: Exception) -> JSONResponse:
            # type only: the exception text can hold paths, SQL or keys
            logger.warning("%s path=%s type=%s", code, request.url.path, type(exc).__name__)
            return _error_response(status, code, message)

        return handler

    for exc_type, (status, code, message) in _KNOWN_ERRORS.items():
        app.add_exception_handler(exc_type, make_handler(status, code, message))

    # Last resort for bugs we did not predict: log everything, tell the client nothing.
    @app.exception_handler(Exception)
    async def on_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error("unexpected error path=%s", request.url.path, exc_info=exc)
        response = _error_response(500, "internal_error", "Something went wrong. Please try again.")
        # for allowed origins only. Without it the browser hides the body from the extension.
        origin = request.headers.get("origin")
        if origin_pattern is not None and origin and origin_pattern.fullmatch(origin):
            response.headers["access-control-allow-origin"] = origin
            response.headers["vary"] = "Origin"
        return response
