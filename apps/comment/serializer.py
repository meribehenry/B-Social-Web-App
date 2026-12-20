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
    post_url = serializers.SerializerMethodField()
    parent_url = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "content", "date_created", "date_edited", "is_edited", "author", "analytics", "post_id", "parent_id", "post_url", "parent_url"]
        read_only_fields = ["id", "content", "date_created", "date_edited", "is_edited", "author", "analytics", "post_id", "parent_id", "post_url", "parent_url"]

    def get_post_url(self, obj:Comment):
        return f"/posts/{obj.post_id}"

    def get_parent_url(self, obj:Comment):
        return f"/posts/{obj.parent_id}"


class CreateCommentSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(required=True)
    content = serializers.CharField(max_length=500)


class EditCommentSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=500)