from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from core.permission import IsActive
from .models import Post
from .service import PostService
from rest_framework import generics
from .serializer import PostSerializer
from core.response import APIErrorResponseHandler, APISuccessResponseHandler
from . import throttle


api_success_response = APISuccessResponseHandler()
api_error_response = APIErrorResponseHandler()


class CreatePostView(APIView):
    permission_classes = [IsAuthenticated, IsActive]
    throttle_classes = [throttle.CreatePostTokenBucketThrottle]

    def post(self, request):
        post_service = PostService()
        result, error = post_service.create_post(request.data, request.user)

        if error:
            return api_error_response.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code")
        )


class EditPostView(APIView):
    throttle_classes = [throttle.EditPostTokenBucketThrottle]
    permission_classes = [IsAuthenticated, IsActive]

    def patch(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")
        post_service = PostService()

        result, error = post_service.edit_post(post_id, request.data, request.user)
  
        if error:
            return api_error_response.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code")
        )


class ViewPostView(generics.RetrieveAPIView):
    queryset = Post.objects.defer("batch_id").select_related("author", "analytics").prefetch_related("medias").all()
    serializer_class = PostSerializer


class ViewPostsView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def get(self, request):
        result, error = PostService().view_posts(request, current_view_instance=self)
        if error:
            return api_error_response.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code"),
            pagination=result.get("pagination")
        )


class DeletePostView(APIView):
    permission_classes = [IsAuthenticated, IsActive]

    def delete(self, request, *args, **kwargs):
        post_id = kwargs.get("pk")
        post_service = PostService()
        
        result, error = post_service.delete_post(post_id, request.user)
        if error:
            return api_error_response.error(
                message=error.get("message"),
                error=error.get("error"),
                status_code=error.get("status_code")
            )

        return api_success_response.success(
            message=result.get("message"),
            data=result.get("data"),
            status_code=result.get("status_code")
        )


class CreateListPostDispatcherView(APIView):

    def get(self, request, *args, **kwargs):
        return ViewPostsView.as_view()(request._request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        return CreatePostView.as_view()(request._request, *args, **kwargs)


class ViewEditDeletePostDispatcherView(APIView):

    def get(self, request, *args, **kwargs):
        view = ViewPostView.as_view()
        return view(request._request, *args, **kwargs)

    def patch(self, request, *args, **kwargs):
        view = EditPostView.as_view()
        return view(request._request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        view = DeletePostView.as_view()
        return view(request._request, *args, **kwargs)