from rest_framework import serializers
from rest_framework.serializers import ValidationError


class ToggleReactionSerializer(serializers.Serializer):
    reaction_type = serializers.CharField(max_length=10)

    def validate_reaction_type(self, value):
        if value.lower() not in ("like", "dislike"):
            raise ValidationError("Invalid reaction type must be either (like) or (dislike)")
        
        return value