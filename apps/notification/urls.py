from django.urls import path
from . import views as notification_views


urlpatterns = [
    path("", notification_views.NotificationView.as_view(), name="list-notification"),
    path("read", notification_views.MarkNotificationAsReadView.as_view(), name="mark-read"),
    path("count", notification_views.NotificationCountView.as_view(), name="notification-count"),
    path("stream", notification_views.NotificationStreamView.as_view(), name="notification-stream"),
    path("<uuid:pk>", notification_views.DeleteNotificationView.as_view(), name="delete-notification"),
]