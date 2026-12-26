from django.http import StreamingHttpResponse
from rest_framework_simplejwt.authentication import JWTAuthentication
from apps.notification.service import NotificationService
from core.clients.redis_client import get_app_redis_client
from core.permission import IsActive
from core.response import APISuccessResponseHandler, APIErrorResponseHandler
from adrf import views as async_views
from rest_framework.permissions import IsAuthenticated
from core.view import BaseView
import time



api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class NotificationView(BaseView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request):

        result, error = NotificationService().get_notifications(request, self, request.user)

        if error:
            return api_error_response_handler.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response_handler.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code"),
        )
    
    def delete(self, request):
        result, error = NotificationService().delete_all_notifications(request.user)

        if error:
            return api_error_response_handler.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response_handler.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code"),
        )


class MarkNotificationAsReadView(BaseView):
    permission_classes = [IsAuthenticated, IsActive]

    def patch(self, request):
        result, error = NotificationService().mark_notifications_as_read(request.data, request.user)
        
        if error:
            return api_error_response_handler.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response_handler.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code"),
        )


class NotificationCountView(BaseView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request):
        result, error = NotificationService().get_notifications_count(request.user)
        
        if error:
            return api_error_response_handler.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response_handler.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code"),
        )


class NotificationStreamView(async_views.APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsActive]

    async def get(self, request):
        redis_client = get_app_redis_client(use_async_redis=True)
        
        current_user_id_str = str(request.user.id)
        last_updated = time.time()
        await redis_client.zadd("online_users", {current_user_id_str:last_updated})

        response = StreamingHttpResponse(
            NotificationService().notification_event_stream(current_user_id_str, redis_client, last_updated),
            content_type="text/event-stream"
            )

        response["X-Accerl-Buffering"] = "no"
        response["Cache-Control"] = "no-cache"
        return response


class DeleteNotificationView(BaseView):
    permission_classes = [IsAuthenticated, IsActive]
    
    def delete(self, request, *args, **kwargs):
        notification_id = kwargs.get("pk")
        result, error = NotificationService().delete_notification(notification_id)

        if error:
            return api_error_response_handler.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response_handler.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code"),
        )