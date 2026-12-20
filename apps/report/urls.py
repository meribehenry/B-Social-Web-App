from django.urls import path
from . import views as report_views


urlpatterns = [
    path("", report_views.CreateListReportsView.as_view(), name="create_list_report"),
    path("<uuid:pk>", report_views.ViewReportView.as_view(), name="view-report"),

]