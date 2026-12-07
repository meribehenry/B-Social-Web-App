from rest_framework import serializers

from apps import analytics
from apps.analytics.models import PostAnalytics
from .models import Post, PostMedia, PostTag
from django.contrib.auth import get_user_model
from apps.user.models import Profile


def get_user_model_class():
    return  get_user_model()


class PostAuthorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["profile_pic_url", "display_name"]


class PostAuthorSerializer(serializers.ModelSerializer):
    profile = PostAuthorProfileSerializer(read_only=True)
    class Meta:
        model = get_user_model_class()
        fields = ["id", "username", "profile"]


class PostMediaSerializer(serializers.ModelSerializer):

    class Meta:
        model = PostMedia
        fields = ["id", "resource_type", "secure_url"]
        

class PostTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostTag
        fields = ["id", "name", "slug"]


class PostAnalyticsSerializer(serializers.ModelSerializer):

    class Meta:
        model = PostAnalytics
        fields = ["like_count", "comment_count", "save_count", "share_count", "verified_total_views", "verified_total_clicks"]


class PostSerializer(serializers.ModelSerializer):
    medias = PostMediaSerializer(many=True, read_only=True)
    tags = PostTagSerializer(many=True, read_only=True)
    author = PostAuthorSerializer(read_only=True)
    analytics = PostAnalyticsSerializer(read_only=True)

    class Meta:
        model = Post
        fields = ["id","title", "content", "date_created", "date_edited", "is_edited", "author", "medias", "tags", "analytics"]
        read_only_fields = ["id","title", "content", "date_created", "date_edited", "is_edited", "author", "medias", "tags", "analytics"]


class TagsSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=50)


class CreatePostSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False, allow_null=True, allow_blank=True, default=None)
    content = serializers.CharField(max_length=3000, required=False, allow_null=True, allow_blank=True, default=None)
    batch_id = serializers.CharField(required=False, allow_null=True, allow_blank=True, default=None)
    idempotency_key = serializers.CharField(required=True)
    tags = serializers.ListField(child=serializers.CharField(max_length=50), required=False, allow_null=True, default=[])


class EditPostSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False, allow_null=True, allow_blank=True, default=None)
    content = serializers.CharField(max_length=3000, required=False, allow_null=True, allow_blank=True, default=None)
    tags = serializers.ListField(child=serializers.CharField(max_length=50), required=False, allow_null=True, default=[])
    batch_id = serializers.CharField(required=False, allow_null=True, allow_blank=True, default=None)

class UserProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = Profile
        fields = ["display_name", "profile_pic_url"]


class SearchResultSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    posts = serializers.SerializerMethodField()

    def get_posts(self, obj):
        posts = getattr(obj, "user_posts", [])[:3]
        return PostSerializer(posts, many=True).data


    class Meta:
        model = get_user_model_class()

        fields = ["id", "username", "gender", "is_active", "date_joined", "email_verified", "role", "profile", "status", "posts"]
        read_only_fields = ["id", "username", "gender", "is_active", "date_joined", "email_verified", "role", "profile", "status", "posts"]




