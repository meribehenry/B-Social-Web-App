from django.urls import path
from . import views as moderation_views


urlpatterns = [
    path("posts/<uuid:pk>/takedown", moderation_views.TakeDownPostView.as_view(), name="takedown-post"),
    path("comments/<uuid:pk>/takedown", moderation_views.TakeDownCommentReplyView.as_view(), name="takedown-comment-and-reply"),
    path("users/<uuid:pk>/role", moderation_views.ChangeUserRoleView.as_view(), name="change-user-role"),
    path("users/<uuid:pk>/status", moderation_views.ChangeUserStatusView.as_view(), name="change-user-status"),
]