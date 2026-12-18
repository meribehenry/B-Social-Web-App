from datetime import datetime, timedelta, timezone
import django_filters

from apps.report.models import Report



class ReportFilter(django_filters.FilterSet):
    recent = django_filters.NumberFilter(method="filter_recent")
    status = django_filters.CharFilter(method="filter_status")


    class Meta:
        model = Report
        fields = ["recent", "status"]

    def filter_recent(self, queryset, name, value):
        treshold = datetime.now(timezone.utc) - timedelta(days=int(value))
        return queryset.filter(date_created__gte=treshold)

    def filter_status(self, queryset, name, value):
        return queryset.filter(status=value.lower())