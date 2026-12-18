from django.urls import path
from . import views as feedback_views


urlpatterns = [
    path("", feedback_views.CreateListFeedbacksView.as_view(), name="create-list-feedbacks"),

]