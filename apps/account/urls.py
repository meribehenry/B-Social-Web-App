from django.urls import path
from . import views as session_views


urlpatterns = [
    path("sessions/<uuid:pk>", session_views.DeleteSessionView.as_view(), name="delete-session"),
    path("sessions", session_views.ListDeleteAllSessionsView.as_view(), name="delete-all-session"),
]