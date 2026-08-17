import time
from collections import defaultdict

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware-based rate limiter to protect all endpoints from abuse.
    Tracks requests in-memory using a sliding-window algorithm based on client IP.
    """

    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # Maps client IP -> list of request timestamps
        self.history = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"

        now = time.time()
        # Evict timestamps outside the current sliding window
        cutoff = now - self.window_seconds
        self.history[client_ip] = [t for t in self.history[client_ip] if t > cutoff]

        if len(self.history[client_ip]) >= self.max_requests:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."},
            )

        self.history[client_ip].append(now)
        return await call_next(request)
