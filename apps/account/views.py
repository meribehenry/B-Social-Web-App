from rest_framework.views import APIView
from apps.account.service import SessionService
from core.response import APISuccessResponseHandler, APIErrorResponseHandler


api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class ListSessionsView(APIView):

    def get(self, request, *args, **kwargs):

        result, error = SessionService().get_sessions(request.user)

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



class DeleteAllSessionView(APIView):

    def post(self, request, *args, **kwargs):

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

    def post(self, request, *args, **kwargs):
        session_id = kwargs.get("pk")
        result, error = SessionService().revoke_a_session(session_id)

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