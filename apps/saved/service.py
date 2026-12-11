from rest_framework import status
from apps.post.service import PostService
from apps.saved.models import SavedPost
from apps.saved.pagination import SavedPostCursorPagination
from apps.saved.serializer import get_saved_post_serializer
from core.response import ServiceResponseBuilder



class SavePostService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def save_post(self, post_id, current_user):
        post = PostService().get_post_model().objects.filter(id=post_id).first()

        if not post:
            return self.result, self.service_response_builder.not_found_error("Post not found")

        _, created = SavedPost.objects.get_or_create(post=post, user=current_user)

        if not created:
            return self.result, self.service_response_builder.conflict_error("Already saved this post") 

        self.result = self.service_response_builder.result(
            message="Post saved successfully",
            status_code=status.HTTP_201_CREATED
        )

        return self.result, self.error


    def view_saved_posts(self, request, current_view_instance, current_user):
        saved_posts = SavedPost.objects.filter(
            user=current_user).all().select_related("post__author", "post__analytics").prefetch_related("post__tags", "post__medias")

        paginator = SavedPostCursorPagination()
        page = paginator.paginate_queryset(saved_posts, request, current_view_instance)

        serializer = get_saved_post_serializer()

        if page is not None:
            data = serializer(page, many=True).data
        else:
            data = serializer(saved_posts, many=True).data

        self.result = self.service_response_builder.result(
            data={"saved_posts": data},
            pagination=paginator.build_pagination_dict()
        )

        return self.result, self.error


    def delete_saved_post(self, post_id, current_user):
        post = PostService().get_post_model().objects.filter(id=post_id).first()

        if not post:
            return self.result, self.service_response_builder.not_found_error("Post not found")

        saved_post = SavedPost.objects.filter(post=post, user=current_user).first()

        if not saved_post:
            return self.result, self.service_response_builder.not_found_error("This post was not saved")

        saved_post.delete()

        return self.service_response_builder.result(message="Post removed successfully"), self.error

        
        
        


