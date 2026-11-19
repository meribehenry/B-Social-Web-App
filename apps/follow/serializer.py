from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.user.models import Profile
from .models import Follow


def get_user_model_class():
    return  get_user_model()


class EditFollowSerializer(serializers.Serializer):
    allow_notifications = serializers.BooleanField()


class FollowAuthorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["profile_pic_url", "display_name"]


class FollowAuthorSerializer(serializers.ModelSerializer):
    profile = FollowAuthorProfileSerializer(read_only=True)
    class Meta:
        model = get_user_model_class()
        fields = ["id", "username", "profile"]


class FollowersSerializer(serializers.ModelSerializer):
    follower = FollowAuthorSerializer()

    class Meta:
        model = Follow
        fields = ["follower", "date_created"]


class FollowingSerializer(serializers.ModelSerializer):
    followed_user = FollowAuthorSerializer()

    class Meta:
        model = Follow
        fields = ["followed_user", "date_created", "allow_notifications"]


# class FollowingIdsSerializer(serializers.Serializer):
#     def to_representation(self, instance):
#         return str(instance.followed_user_id) 


# class FollowersIdsSerializer(serializers.Serializer):
#     def to_representation(self, instance):
#         return str(instance.follower_id) 
