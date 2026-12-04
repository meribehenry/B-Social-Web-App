from datetime import datetime, timedelta
from apps.analytics.serializer import CommentAnalyticsSerializer, DailySiteAnalyticsSerializer, PostAnalyticsSerializer
from apps.comment.service import CommentReplyService
from core.response import ServiceResponseBuilder
from ..models import CommentAnalytics, DailySiteAnalytics, PostAnalytics
from apps.post.service import PostService



class RetrieveAnalyticsService():
    """
    This handles the recording of post views and post clicks events 
    """

    def __init__(self) -> None:
        self.error = {}
        self.result = {}
        self.service_response_builder = ServiceResponseBuilder()


    def view_post_analytics(self, post_id, current_user):
        post = PostService().get_post_model().objects.select_related("author").filter(id=post_id).first()

        if not post:
            self.error = self.service_response_builder.not_found_error("Post not found")
            return self.result, self.error

        if post.author != current_user:
            self.error = self.service_response_builder.forbidden_error("You are not allowed to view this resource")
            return self.result, self.error

        post_analytics = PostAnalytics.objects.filter(post_id=post.id).first()

        self.result = self.service_response_builder.result(
            data=PostAnalyticsSerializer(post_analytics).data
        )

        return self.result, self.error


    def view_comment_analytics(self, comment_id, current_user):
        comment = CommentReplyService().get_comment_model().objects.select_related("author").filter(id=comment_id).first()

        if not comment:
            self.error = self.service_response_builder.not_found_error("Not found")
            return self.result, self.error

        if comment.author != current_user:
            self.error = self.service_response_builder.forbidden_error("You are not allowed to view this resource")
            return self.result, self.error

        comment_analytics = CommentAnalytics.objects.filter(comment_id=comment.id).first()

        data = CommentAnalyticsSerializer(comment_analytics).data

        if comment.parent is not None:
            data["reply_id"] = data.get("comment_id")
            data.pop("comment_id")

        self.result = self.service_response_builder.result(data=data)

        return self.result, self.error


    def view_site_analytics(self, current_user):

        if current_user.role != "admin":
            self.error = self.service_response_builder.forbidden_error("You are not allowed to view this resource")
            return self.result, self.error 


        site_analytics = DailySiteAnalytics.objects.filter(date=datetime.today().strftime("%d-%m-%Y")) 

        if not site_analytics:
            site_analytics = DailySiteAnalytics.objects.filter(date=(datetime.today()-timedelta(days=2)).strftime("%d-%m-%Y"))


        self.result = self.service_response_builder.result(data=DailySiteAnalyticsSerializer(site_analytics).data)

        return self.result, self.error