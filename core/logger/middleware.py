
from inspect import iscoroutinefunction
from .context import current_request, current_request_id
from .logger_client import get_logger
import time
import uuid


logger = get_logger(__name__)


class RequestLoggingMiddleware:
    sync_capable = True
    async_capable = True

    def __init__(self, get_response):
        self.get_response = get_response
        self.is_async = iscoroutinefunction(self.get_response)

    def __call__(self, request):
        if self.is_async:
            return self.__acall__(request)
        return self._sync_call(request)

    def _prepare_request(self, request):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.start_time = time.time()

        token_req = current_request.set(request)
        token_id = current_request_id.set(request_id)

        logger.info(
            "Request Starting",
            extra={
                "request_id": request_id,
                "path": request.path,
                "method": request.method,
            },
        )
        return request_id, token_req, token_id

    def _finalize_response(self, request, response, request_id):
        duration_ms = (time.time() - request.start_time) * 1000
        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "path": request.path,
                "method": request.method,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
            },
        )
        response["X-Request-ID"] = request_id
        return response

    def _sync_call(self, request):
        request_id, token_req, token_id = self._prepare_request(request)
        try:
            response = self.get_response(request)
            return self._finalize_response(request, response, request_id)
        finally:
            current_request.reset(token_req)
            current_request_id.reset(token_id)

    async def __acall__(self, request):
        request_id, token_req, token_id = self._prepare_request(request)
        try:
            response = await self.get_response(request)
            return self._finalize_response(request, response, request_id)
        finally:
            current_request.reset(token_req)
            current_request_id.reset(token_id)
