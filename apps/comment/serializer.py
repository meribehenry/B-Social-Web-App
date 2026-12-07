from rest_framework import serializers

from apps.analytics.models import CommentAnalytics
from .models import Comment
from django.contrib.auth import get_user_model
from apps.user.models import Profile


def get_user_model_class():
    return  get_user_model()


class CommentAuthorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["profile_pic_url", "display_name"]


class CommentAuthorSerializer(serializers.ModelSerializer):
    profile = CommentAuthorProfileSerializer(read_only=True)
    class Meta:
        model = get_user_model_class()
        fields = ["id", "username", "profile"]

class CommentAnalyticsSerializer(serializers.ModelSerializer):
    pass
    class Meta:
        model = CommentAnalytics
        fields = ["like_count", "reply_count",  "share_count"]

class CommentSerializer(serializers.ModelSerializer):
    author = CommentAuthorSerializer(read_only=True)
    analytics = CommentAnalyticsSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "content", "date_created", "date_edited", "is_edited", "author", "analytics"]
        read_only_fields = ["id", "content", "date_created", "date_edited", "is_edited", "author", "analytics"]


class CreateCommentSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(required=True)
    content = serializers.CharField(max_length=500)


class EditCommentSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=500)