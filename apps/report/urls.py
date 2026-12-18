from django.urls import path
from . import views as report_views


urlpatterns = [
    path("<uuid:pk>", report_views.ViewReportView.as_view(), name="view-report"),

]