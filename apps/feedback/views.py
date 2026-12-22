from rest_framework.views import APIView
from apps.feedback.service import FeedbackService
from core.permission import IsActive
from core.response import APISuccessResponseHandler, APIErrorResponseHandler
from rest_framework.permissions import IsAuthenticated



api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class CreateListFeedbacksView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request):

        result, error = FeedbackService().view_feedbacks(request, self)

        if error:
            return api_error_response_handler.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code"),
            )

        return api_success_response_handler.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code"),
            pagination=result.get("pagination")
        )


    def post(self, request):
        
        result, error = FeedbackService().create_feedback(request.data, request.user)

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