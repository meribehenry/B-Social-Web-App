from rest_framework.views import APIView
from .service import SavePostService
from core.response import APISuccessResponseHandler, APIErrorResponseHandler



api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class SaveDeletePostView(APIView):

    def post(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")

        result, error = SavePostService().save_post(post_id, request.user)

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
    

    def delete(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")

        result, error = SavePostService().delete_saved_post(post_id, request.user)
        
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



class ViewSavedPostsView(APIView):

    def post(self, request, *args, **kwargs):

        result, error = SavePostService().view_saved_posts(request, self, request.current_user)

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
