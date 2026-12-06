from django.urls import path
from . import views as saves_views


urlpatterns = [
    path("", saves_views.ViewSavedPostsView.as_view(), name="view-saved-posts"),
]