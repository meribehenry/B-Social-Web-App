from rest_framework import serializers
from apps.post.serializer import PostSerializer
from apps.saved.models import SavedPost



def get_saved_post_serializer():

    class SavedPostSerializer(serializers.ModelSerializer):
        post = PostSerializer(read_only=True)

        class Meta:
            model = SavedPost
            fields = ["id", "post", "date_created"]
            read_only_fields = ["id", "post", "date_created"]

    return SavedPostSerializer
