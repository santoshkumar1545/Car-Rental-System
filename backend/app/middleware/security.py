"""Security response headers and sliding-window rate limiting middleware."""
from collections import defaultdict, deque
import time
from typing import Deque, Dict

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config.settings import Settings


class SlidingWindowRateLimiter:
    """Thread-safe-enough in-process sliding window rate limiter for auth endpoints."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def is_allowed(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        bucket = self._hits[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
            return False, retry_after
        bucket.append(now)
        return True, 0


class SecurityMiddleware(BaseHTTPMiddleware):
    """Attach hardened security headers and enforce rate limits on sensitive auth routes."""

    AUTH_PROTECTED_PATHS = (
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/api/v1/auth/forgot-password",
        "/api/v1/auth/reset-password",
    )

    def __init__(self, app: FastAPI, settings: Settings) -> None:
        super().__init__(app)
        self.settings = settings
        self.limiter = SlidingWindowRateLimiter(
            max_requests=settings.RATE_LIMIT_AUTH_MAX_REQUESTS,
            window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
        )

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if (
            self.settings.RATE_LIMIT_ENABLED
            and request.method == "POST"
            and any(path.startswith(prefix) for prefix in self.AUTH_PROTECTED_PATHS)
        ):
            client_ip = request.client.host if request.client else "unknown"
            key = f"{client_ip}:{path}"
            allowed, retry_after = self.limiter.is_allowed(key)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                    content={
                        "success": False,
                        "error": "Too Many Requests",
                        "detail": "Rate limit exceeded. Please wait before trying again.",
                    },
                )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        if path.startswith("/api/v1/auth") or path.startswith("/api/v1/payments"):
            response.headers["Cache-Control"] = "no-store"

        return response
