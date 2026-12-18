from rest_framework import serializers

from apps.feedback.models import Feedback


class CreateFeedbackSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(required=True)
    message = serializers.CharField(max_length=500)



class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = ["id", "message", "date_created"]