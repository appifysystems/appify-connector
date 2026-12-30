"""One log line per request: who called, from where, what, and the result.

Never logs passwords, tokens, or request bodies.
"""

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("appify_connector.access")

_QUIET_PATHS = ("/healthz", "/livez", "/readyz")


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "-"


class AccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            path = request.url.path
            if not path.endswith(_QUIET_PATHS):
                caller = getattr(request.state, "caller", None) or "-"
                logger.info(
                    "access ip=%s method=%s path=%s status=%s ms=%d caller=%s ua=%r",
                    client_ip(request),
                    request.method,
                    path,
                    status,
                    (time.perf_counter() - start) * 1000,
                    caller,
                    request.headers.get("user-agent", "-")[:200],
                )
