from django.db.models import F, Count, Q
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta
from .models import Post
import uuid
import django_filters


class PostFilter(django_filters.FilterSet):
    author = django_filters.CharFilter(method='filter_author')
    recent = django_filters.NumberFilter(method='filter_recent')
    is_liked = django_filters.BooleanFilter(method='filter_is_liked')
    trending = django_filters.BooleanFilter(method='filter_trending')
    has_media = django_filters.BooleanFilter(method='filter_has_media')
    doomscroll = django_filters.BooleanFilter(method='filter_doomscroll')



    class Meta:
        model = Post
        fields = ['author', 'recent', 'is_liked', 'trending', 'has_media', 'doomscroll']

    def filter_author(self, queryset, name, value):
        value = value.strip()
        try:
            # It a valid uuid
            return queryset.filter(author__id=value)
        except ValueError:
            return queryset.filter(author__username=value)
        

    def filter_recent(self, queryset, name, value):
        threshold = timezone.now() - timedelta(days=int(value))
        return queryset.filter(date_created__gte=threshold)
    

    def filter_is_liked(self, queryset, name, value):
        request = getattr(self, 'request', None)
        if request and request.user.is_authenticated and value:
            return queryset.filter(reactions__user=request.user, reactions__reaction_type="like").distinct()
        return queryset
    

    def filter_trending(self, queryset, name, value):
        if not value:
            return queryset
        last_week = timezone.now() - timedelta(days=7)

        return queryset.filter(date_created__gte=last_week).annotate(
            engagement_score = (
                Coalesce(F('analytics__like_count'), 0) * 1.5 +
                Coalesce(F('analytics__verified_total_views'), 0) * 0.2 +
                Coalesce(F('analytics__comment_count'), 0) * 5 +
                Coalesce(F('analytics__share_count'), 0) * 3 +
                Coalesce(F('analytics__verified_total_clicks'), 0) * 0.2 +
                Coalesce(F('analytics__save_count'), 0) * 0.5

            )
        ).order_by('-engagement_score')
    

    def filter_has_media(self, queryset, name, value):
        if value:
            return queryset.filter(media__isnull=False).distinct()
        return queryset.filter(media__isnull=True)
    

    def filter_doomscroll(self, queryset, name, value):
        if value:
            return queryset.annotate(
                media_count=Count("medias", distinct=True)
            ).filter(
                media_count=1,
                medias__resource_type="video"
            ).distinct()