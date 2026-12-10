"""Consistent, safe API error responses (never leak internals or secrets)."""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.retry_after = retry_after


def error_payload(code: str, message: str, retry_after: int | None = None) -> dict:
    payload: dict = {"error": {"code": code, "message": message}}
    if retry_after is not None:
        payload["error"]["retry_after_seconds"] = retry_after
    return payload


async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    headers = {}
    if exc.retry_after is not None:
        headers["Retry-After"] = str(exc.retry_after)
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(exc.code, exc.message, exc.retry_after),
        headers=headers,
    )
