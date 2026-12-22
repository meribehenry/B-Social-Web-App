from rest_framework import status
from rest_framework.views import APIView
from apps.analytics.services.ingestion_service import IngestionService
from apps.analytics.services.retrieval_service import RetrieveAnalyticsService
from apps.analytics.services.traffic_service import SiteTrafficService
from core.permission import IsAdmin, IsActive
from core.response import APIErrorResponseHandler, APISuccessResponseHandler
from .tasks import increment_metrics_task
from rest_framework.permissions import IsAuthenticated
import uuid



api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class IngestionView(APIView):
    permission_classes = [IsActive]

    def post(self, request):
        result, error = IngestionService().record_post_event(request, request.data)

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


class RecordSiteTrafficView(APIView):

    def post(self, request):
        result, error = SiteTrafficService().record_site_event(request)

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


class PostAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsActive]


    def get(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")
        result, error = RetrieveAnalyticsService().view_post_analytics(post_id, request.user)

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


class CommentAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request, *args, **kwargs):
        comment_id = kwargs.get("pk")
        result, error = RetrieveAnalyticsService().view_comment_analytics(comment_id, request.user)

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


class SiteTrafficAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin, IsActive]

    def get(self, request, *args, **kwargs):

        result, error = RetrieveAnalyticsService().view_site_analytics(request.user)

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


class CountPostShareView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def post(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")
        
        increment_metrics_task(str(post_id), "post", "share", str(uuid.uuid4()), 1)

        return api_success_response_handler.success(
            status_code=status.HTTP_202_ACCEPTED
        )


class CountCommentShareView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def post(self, request, *args, **kwargs):
        comment_id = kwargs.get("pk")
        
        increment_metrics_task(str(comment_id), "comment", "share", str(uuid.uuid4()), 1)

        return api_success_response_handler.success(
            status_code=status.HTTP_202_ACCEPTED
        )