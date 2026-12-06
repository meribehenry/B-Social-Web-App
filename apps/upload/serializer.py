from rest_framework import serializers


class MediaInfoSerializer(serializers.Serializer):
    # resource_type = serializers.ChoiceField(choices=["video", "image"])
    extension = serializers.ChoiceField(choices=["png", "img", "mp4", "jpg", "jpeg", "avif", "mkv"])
    size = serializers.IntegerField()
    purpose = serializers.ChoiceField(choices=["post", "profile_pic", "profile_banner"])


    def validate(self, data):
        
        extension = data.get("extension")
        purpose = data.get("purpose")
        size = data.get("size")    

        if purpose in {"profile_pic", "profile_banner"} and extension not in  {"png", "img", "jpg", "jpeg"}:
            raise serializers.ValidationError("Profile picture or profile banner must be an image")

        if purpose in {"profile_pic", "profile_banner"} and size > 20971520:
            raise serializers.ValidationError("Size cannot be more than 20MB")
        
        if purpose == "post" and size > 104857600:
            raise serializers.ValidationError("Size cannot be more than 100MB")
        
        return data
    

class MediaUploadSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(required=True)
    files_info = MediaInfoSerializer(many=True)