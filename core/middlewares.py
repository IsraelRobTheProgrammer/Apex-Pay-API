# import uuid
# from fastapi import Request
# from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
# import time

# from starlette.responses import Response


# class LoggingMiddleware(BaseHTTPMiddleware):
#     async def dispatch(
#         self, request: Request, call_next: RequestResponseEndpoint
#     ) -> Response:
#         request_id = str(uuid.uuid4)
#         return await super().dispatch(request, call_next)
