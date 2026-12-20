from rest_framework import serializers


class TakeDownSerializer(serializers.Serializer):
    report_id = serializers.CharField(max_length=36, required=False, allow_null=True, allow_blank=True, default=None)


class ChangeStatusSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=10)
    report_id = serializers.CharField(max_length=36, required=False, allow_null=True, allow_blank=True, default=None)


    def validate_status(self, value):
        if value.lower() not in {"suspended", "active"}:
            raise serializers.ValidationError("Invalid status. Status can either be 'suspended' or 'active' ")
        
        return value


class ChangeRoleSerializer(serializers.Serializer):
    role = serializers.CharField(max_length=10)

    def validate_status(self, value):
        if value.lower() in {"admin", "moderator", "user"}:
            raise serializers.ValidationError("Invalid role. Role can either be 'admin' or 'moderator' or 'user'")
        
        return value