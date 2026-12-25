from rest_framework.views import APIView
from apps.account.service import SessionService
from core.permission import IsActive
from core.response import APISuccessResponseHandler, APIErrorResponseHandler
from rest_framework.permissions import IsAuthenticated
from .schema import list_sessions_schema, log_out_all_schema, revoke_a_session_schema


api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class ListDeleteAllSessionsView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    @list_sessions_schema
    def get(self, request, *args, **kwargs):

        result, error = SessionService().get_sessions(request, request.user)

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

    @log_out_all_schema
    def delete(self, request, *args, **kwargs):

        result, error = SessionService().logout_out_all(request.user, request)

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


class DeleteSessionView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    @revoke_a_session_schema
    def delete(self, request, *args, **kwargs):
        session_id = kwargs.get("pk")
        result, error = SessionService().revoke_a_session(request, session_id, request.user)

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