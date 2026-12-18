from rest_framework import serializers


class ChangeStatusSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=10)

    def validate_status(self, value):
        if value.lower() in {"suspended", "active"}:
            raise serializers.ValidationError("Invalid status. Status can either be 'suspended' or 'active' ")
        
        return value


class ChangeRoleSerializer(serializers.Serializer):
    role = serializers.CharField(max_length=10)

    def validate_status(self, value):
        if value.lower() in {"admin", "moderator", "user"}:
            raise serializers.ValidationError("Invalid role. Role can either be 'admin' or 'moderator' or 'user'")
        
        return value