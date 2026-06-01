from __future__ import annotations

import asyncio
import time
import uuid
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import Settings


class InMemoryRateLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def allow(self, key: str) -> bool:
        now = time.monotonic()
        window_start = now - self.window_seconds

        async with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= window_start:
                hits.popleft()

            if len(hits) >= self.limit:
                return False

            hits.append(now)
            return True


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def _request_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id")
    return incoming if incoming and len(incoming) <= 128 else str(uuid.uuid4())


def _rate_limit_response(request_id: str) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"message": "Too many requests. Please try again later.", "requestId": request_id},
        headers={"X-Request-ID": request_id},
    )


def _set_security_headers(response: Response, settings: Settings) -> None:
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    if settings.is_production:
        response.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains",
        )


def install_middlewares(app: FastAPI, settings: Settings) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_rate_limiter = InMemoryRateLimiter(
        limit=settings.api_rate_limit,
        window_seconds=settings.api_rate_window_seconds,
    )
    app.state.auth_rate_limiter = InMemoryRateLimiter(
        limit=settings.auth_rate_limit,
        window_seconds=settings.auth_rate_window_seconds,
    )

    @app.middleware("http")
    async def request_context_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = _request_id(request)
        request.state.request_id = request_id

        if request.url.path.startswith("/v1") and not await api_rate_limiter.allow(
            client_key(request)
        ):
            response = _rate_limit_response(request_id)
            _set_security_headers(response, settings)
            return response

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        _set_security_headers(response, settings)
        return response
