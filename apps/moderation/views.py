from rest_framework.views import APIView
from apps.moderation.service import ModerationService
from core.response import APISuccessResponseHandler, APIErrorResponseHandler


api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class TakeDownPostView(APIView):

    def post(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")

        result, error = ModerationService().takedown_post(post_id, request.user, request.GET.get("report_id"))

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


class TakeDownCommentReplyView(APIView):

    def post(self, request, *args, **kwargs):
        comment_id = kwargs.get("pk")

        result, error = ModerationService().takedown_comment_or_reply(comment_id, request.user, request.GET.get("report_id"))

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



class ChangeUserStatusView(APIView):

    def post(self, request, *args, **kwargs):
        user_id = kwargs.get("pk")
        result, error = ModerationService().change_user_status(user_id, request.current_user, request.data, request.GET.get("report_id"))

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


class ChangeUserRoleView(APIView):

    def post(self, request, *args, **kwargs):
        user_id = kwargs.get("pk")
        result, error = ModerationService().assign_role(user_id, request.current_user, request.data)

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