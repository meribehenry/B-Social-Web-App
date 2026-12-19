from django.urls import path
from . import views as session_views


urlpatterns = [
    path("sessions/<uuid:pk>/takedown", session_views.DeleteSessionView.as_view(), name="delete-session"),
    path("sessions", session_views.DeleteAllSessionView.as_view(), name="delete-all-session"),
]