import uuid

from rest_framework import serializers
from apps.notification.models import Activity, Notification
from django.contrib.auth import get_user_model
from apps.post.models import Post, PostMedia
from apps.comment.models import Comment
from apps.user.models import Profile



class NotificationUserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["profile_pic_url", "display_name"]


class NotificationUserSerializer(serializers.ModelSerializer):
    profile = NotificationUserProfileSerializer(read_only=True)
    class Meta:
        model = get_user_model()
        fields = ["id", "username", "profile"]


class NotificationPostMediaSerializer(serializers.ModelSerializer):

    class Meta:
        model = PostMedia
        fields = ["id", "resource_type", "secure_url"]


class NotificationPostSerializer(serializers.ModelSerializer):
    author = NotificationUserSerializer(read_only=True)
    medias = NotificationPostMediaSerializer(many=True)

    class Meta:
        model = Post
        fields = ["id", "title", "content", "medias", "date_created", "author"]


class NotificationCommentSerializer(serializers.ModelSerializer):
    author = NotificationUserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "content", "date_created", "author"]
        read_only_fields = ["id", "content", "is_edited", "author"]


class NotificationSerializer(serializers.ModelSerializer):
    actor = NotificationUserSerializer()
    recipient = NotificationUserSerializer()
    post = NotificationPostSerializer()
    comment = NotificationCommentSerializer()

    class Meta:
        model = Notification
        fields = ["id", "actor", "recipient","is_read", "date_created", "info_text", "post", "comment", "reply"]
        read_only_fields = ["id", "actor", "recipient","is_read", "date_created", "info_text", "post", "comment", "reply"]


class ActivitySerializer(serializers.ModelSerializer):
    actor = NotificationUserSerializer()
    target_user = NotificationUserSerializer()
    post = NotificationPostSerializer()
    comment = NotificationCommentSerializer()

    class Meta:
        model = Activity
        fields = ["id", "actor", "date_created", "post", "comment", "target_user"]
        read_only_fields = ["id", "actor",  "date_created", "post", "comment", "target_user"]


class MarkNotificationAsReadSerializer(serializers.Serializer):
    notification_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False, max_length=30)
    
    