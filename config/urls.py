"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf import settings
from django.urls import include, path
from apps.follow import views as follow_view
from apps.reaction import views as reaction_view
from apps.analytics import views as analytics_view
from apps.saved import views as saved_view
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)



urlpatterns = [
    path('admin/', admin.site.urls),
    path(settings.BASE_URL + 'auth/', include("apps.authentication.urls")),
    path(settings.BASE_URL + 'uploads/', include("apps.upload.urls")),
    path(settings.BASE_URL + 'posts/', include("apps.post.urls")),
    path(settings.BASE_URL + 'users/', include("apps.user.urls")),
    path(settings.BASE_URL + 'comments/', include("apps.comment.urls")),
    path(settings.BASE_URL + 'posts/<uuid:pk>/comments', include("apps.comment.urls")),
    path(settings.BASE_URL + 'users/<uuid:pk>/follow/', follow_view.FollowView.as_view(), name="follow"),
    path(settings.BASE_URL + 'users/<uuid:pk>/followers/', follow_view.GetFollowersView.as_view(), name="followers"),
    path(settings.BASE_URL + 'users/<uuid:pk>/following/', follow_view.GetFollowingView.as_view(), name="following"),
    path(settings.BASE_URL + 'posts/<uuid:pk>/reaction', reaction_view.PostReactionView.as_view(), name="post-reaction"),
    path(settings.BASE_URL + 'comments/<uuid:pk>/reaction', reaction_view.CommentReplyReactionView.as_view(), name="comment-reaction"),
    path(settings.BASE_URL + 'posts/reaction', reaction_view.GetPostReactionView.as_view(), name="post-reaction"),
    path(settings.BASE_URL + 'comments/reaction', reaction_view.GetCommentReplyReactionView.as_view(), name="comment-reaction"),
    path(settings.BASE_URL + 'notifications/', include("apps.notification.urls")),
    path(settings.BASE_URL + 'analytics/', include("apps.analytics.urls")),
    path(settings.BASE_URL + 'posts/<uuid:pk>/analytics', analytics_view.PostAnalyticsView.as_view(), name="get-post-analytics"),
    path(settings.BASE_URL + 'comments/<uuid:pk>/analytics', analytics_view.CommentAnalyticsView.as_view(), name="get-comment-analytics"),
    path(settings.BASE_URL + 'admin/site/analytics', analytics_view.SiteTrafficAnalyticsView.as_view(), name="get-site-analytics"),
    path(settings.BASE_URL + 'admin/site/analytics', analytics_view.SiteTrafficAnalyticsView.as_view(), name="get-site-analytics"),
    path(settings.BASE_URL + 'saved/', include("apps.saved.urls")),
    path(settings.BASE_URL + 'posts/<uuid:pk>/save', saved_view.SaveDeletePostView.as_view(), name="save-delete-post"),
    path(settings.BASE_URL + 'posts/<uuid:pk>/share', analytics_view.CountPostShareView.as_view(), name="count-post-share"),
    path(settings.BASE_URL + 'comments/<uuid:pk>/share', analytics_view.CountCommentShareView.as_view(), name="count-comment-share"),
    path(settings.BASE_URL + 'reports/', include("apps.report.urls")),
    path(settings.BASE_URL + 'feedbacks/', include("apps.feedback.urls")),
    path(settings.BASE_URL + 'moderation/', include("apps.moderation.urls")),
    path(settings.BASE_URL + 'account/', include("apps.account.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    # Interactive UIs while running Django
    path("api/docs/swagger/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/docs/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),



]


if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls))
    ] + urlpatterns