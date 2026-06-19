import time
import uuid
import structlog

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

logger = structlog.get_logger()


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        try:
            request_id = str(uuid.uuid4())
            # Attach request id to logger context
            structlog.contextvars.clear_contextvars()
            structlog.contextvars.bind_contextvars(request_id=request_id)

            start_time = time.time()
            response = await call_next(request)

            process_time = time.time() - start_time

            logger.info(
                "request_processed",
                path=request.url.path,
                method=request.method,
                status_code=response.status_code,
                duration=f"{process_time:.4f}s",
            )
            response.headers["X-Request-ID"] = request_id
            return response
        except Exception as exc:
            logger.error(
                "Request failed: ",
                method=request.method,
                request_url=request.url,
                reason=exc,
            )
            return JSONResponse(
                status_code=500, content={"error": "Internal server error"}
            )


def register_middleware(app):
    app.add_middleware(RequestLoggingMiddleware)
