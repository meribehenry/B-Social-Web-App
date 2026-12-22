from rest_framework.views import APIView
from core.permission import IsActive
from core.response import APISuccessResponseHandler, APIErrorResponseHandler
from apps.reaction.service import CommentReplyReactionService, PostReactionService
from rest_framework.permissions import IsAuthenticated


api_success_response_handler, api_error_response_handler = APISuccessResponseHandler(), APIErrorResponseHandler()


class PostReactionView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def post(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")

        result, error = PostReactionService().toggle_reaction(post_id, request.user, request.data)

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
            pagination=result.get("pagination")
        )


    def delete(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")

        result, error = PostReactionService().remove_reaction(post_id, request.user)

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
            pagination=result.get("pagination")
        )
    

class GetPostReactionView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request, *args, **kwargs):
        
        result, error = PostReactionService().get_reacted_post_ids(request.user, reaction_type=request.GET.get("reaction_type"))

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
            pagination=result.get("pagination")
        )


class CommentReplyReactionView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def post(self, request, *args, **kwargs):
        comment_id = kwargs.get("pk")

        result, error = CommentReplyReactionService().toggle_reaction(comment_id, request.user, request.data)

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
            pagination=result.get("pagination")
        )


    def delete(self, request, *args, **kwargs):
        comment_id = kwargs.get("pk")

        result, error = CommentReplyReactionService().remove_reaction(comment_id, request.user)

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
            pagination=result.get("pagination")
        )
    

class GetCommentReplyReactionView(APIView):
    permission_classes = [IsAuthenticated, IsActive]
    
    def get(self, request, *args, **kwargs):

        result, error = CommentReplyReactionService().get_reacted_comment_ids(request.user, reaction_type=request.GET.get("reaction_type"))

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
            pagination=result.get("pagination")
        )