"""Small in-memory per-session/IP rate limiter (single-instance free tier)."""
from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from utils.errors import error_payload


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limit_per_minute: int = 30):
        super().__init__(app)
        self.limit = max(1, limit_per_minute)
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/api/"):
            key = request.headers.get("x-session-id") or (
                request.client.host if request.client else "unknown"
            )
            now = time.monotonic()
            window = self._hits[key]
            while window and window[0] <= now - 60:
                window.popleft()
            if len(window) >= self.limit:
                retry = max(1, int(60 - (now - window[0])))
                return JSONResponse(
                    status_code=429,
                    content=error_payload(
                        "rate_limited",
                        "Too many requests. Please wait before trying again.",
                        retry,
                    ),
                    headers={"Retry-After": str(retry)},
                )
            window.append(now)
        return await call_next(request)
