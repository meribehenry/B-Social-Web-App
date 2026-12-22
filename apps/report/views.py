from rest_framework.views import APIView
from apps.report.service import ReportService
from core.permission import IsActive, IsAdminOrModerator
from core.response import APISuccessResponseHandler, APIErrorResponseHandler
from rest_framework.permissions import IsAuthenticated




api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class CreateListReportsView(APIView):

    def get_permissions(self, request):
        if request.method == "POST":
            return [IsAuthenticated, IsActive]
        return [IsAuthenticated, IsActive, IsAdminOrModerator]

    def get(self, request):

        result, error = ReportService().view_reports(request, self)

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


    def post(self, request):
        result, error = ReportService().create_report(request.data, request.user)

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


class ViewReportView(APIView):
    permission_classes = [IsAuthenticated, IsActive, IsAdminOrModerator]
    def post(self, request, *args, **kwargs):
        report_id = kwargs.get("pk")
        result, error = ReportService().edit_report(report_id, request.data, request.user)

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


