from rest_framework import serializers
from apps.analytics.models import CommentAnalytics, DailySiteAnalytics, PostAnalytics


class IngestionSerializer(serializers.Serializer):
    batch_id = serializers.CharField(max_length=36)
    time_sent = serializers.DateTimeField(required=False, default=None)
    views = serializers.ListField(child=serializers.CharField(max_length=36), allow_empty=True, max_length=50)
    clicks = serializers.ListField(child=serializers.CharField(max_length=36), allow_empty=True, max_length=50)


    def validate(self, data):
        views, clicks = data.get("views"), data.get("clicks")

        if not views and not clicks:
            raise serializers.ValidationError("Views and clicks cannot be both empty")

        return data


class PostAnalyticsSerializer(serializers.ModelSerializer):

    class Meta:
        model = PostAnalytics

        fields = [
            "total_views", "verified_total_views", "total_unique_views", "verified_total_unique_views",
            "total_clicks", "verified_total_clicks", "total_unique_clicks", "verified_total_unique_clicks",
            "like_count", "dislike_count", "comment_count", "save_count", "share_count", "date_updated",
            "post_id"
        ]

        read_only_fields = [
            "total_views", "verified_total_views", "total_unique_views", "verified_total_unique_views",
            "total_clicks", "verified_total_clicks", "total_unique_clicks", "verified_total_unique_clicks",
            "like_count", "dislike_count", "comment_count", "save_count", "share_count", "date_updated",
            "post_id"
        ]


class CommentAnalyticsSerializer(serializers.ModelSerializer):

    class Meta:
        model = CommentAnalytics
        fields = ["like_count", "dislike_count", "reply_count", "share_count", "date_updated", "comment_id"]
        read_only_fields = ["like_count", "dislike_count", "reply_count", "share_count", "date_updated", "comment_id"]



class DailySiteAnalyticsSerializer(serializers.ModelSerializer):

    class Meta:
        model = DailySiteAnalytics
        fields = ["dau", "mau", "new_users", "total_users", "total_unique_visits", "daily_unique_visits"]
        read_only_fields = ["dau", "mau", "new_users", "total_users", "total_unique_visits", "daily_unique_visits"]

        
