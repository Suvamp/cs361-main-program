"""Request timing middleware.

"Get directions" is mapped to the Responsiveness quality attribute, so we
measure it from day one: every response carries an X-Response-Time-Ms
header and slow requests are logged. This turns Responsiveness from a
vibe into a number you can put in your README.
"""
import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("routewise.timing")

SLOW_THRESHOLD_MS = 500


class TimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.1f}"
        if elapsed_ms > SLOW_THRESHOLD_MS:
            logger.warning("slow request: %s %s took %.1f ms",
                           request.method, request.url.path, elapsed_ms)
        return response
