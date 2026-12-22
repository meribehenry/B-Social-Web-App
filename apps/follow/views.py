from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from core.permission import IsActive
from .service import FollowerService
from rest_framework import generics
from core.response import APIErrorResponseHandler, APISuccessResponseHandler


api_success_response_handler = APISuccessResponseHandler()
api_error_response_handler = APIErrorResponseHandler()


class FollowView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def post(self, request, *args, **kwargs):
        user_to_follow_id = kwargs.get("pk")
        follow_service = FollowerService()

        result, error = follow_service.follow_user(user_to_follow_id, request.user)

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
    

    def patch(self, request, *args, **kwargs):
        followed_user_id = kwargs.get("pk")
        follow_service = FollowerService()

        result, error = follow_service.edit_follow(followed_user_id, request.user, request.data)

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
        user_to_follow_id = kwargs.get("pk")
        follow_service = FollowerService()

        result, error = follow_service.unfollow_user(user_to_follow_id, request.user)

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


class GetFollowersView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request, *args, **kwargs):
        user_id = kwargs.get("pk")
        follow_service = FollowerService()

        result, error = follow_service.get_followers(request, self, user_id)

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


class GetFollowingView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request, *args, **kwargs):
        user_id = kwargs.get("pk")
        follow_service = FollowerService()

        result, error = follow_service.get_following(request, self, user_id)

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