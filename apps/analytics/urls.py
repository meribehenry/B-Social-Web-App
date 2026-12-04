from django.urls import path
from . import views as analytics_views


urlpatterns = [
    path("events/batch", analytics_views.IngestionView.as_view(), name="record-views-and-clicks"),
    path("page-views", analytics_views.RecordSiteTrafficView.as_view(), name="record-site-traffic-view"),

]