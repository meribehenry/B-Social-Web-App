from datetime import datetime, timedelta, timezone
from django.db.models.aggregates import Count
from apps.notification.models import Activity, Notification
import django_filters



class NotificationFilter(django_filters.FilterSet):
    recent = django_filters.NumberFilter(method="filter_recent")

    class Meta:
        model = Notification
        fields = ["recent"]

    def filter_recent(self, queryset, name, value):
        treshold = datetime.now(timezone.utc) - timedelta(days=int(value))
        return queryset.filter(date_created__gte=treshold)


class ActivityFilter(django_filters.FilterSet):
    recent = django_filters.NumberFilter(method="filter_recent")

    class Meta:
        model = Activity
        fields = ["recent"]

    def filter_recent(self, queryset, name, value):
        treshold = datetime.now(timezone.utc) - timedelta(days=int(value))
        return queryset.filter(date_created__gte=treshold)