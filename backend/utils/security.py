"""Session isolation helpers."""
from __future__ import annotations

import re

from fastapi import Header

from utils.errors import ApiError

_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


def require_session_id(x_session_id: str | None = Header(default=None)) -> str:
    """Each browser generates a random session id; conversations are scoped to it.

    This is isolation between anonymous sessions, not user authentication.
    """
    if not x_session_id or not _SESSION_RE.match(x_session_id):
        raise ApiError(400, "invalid_session", "A valid X-Session-Id header is required.")
    return x_session_id
