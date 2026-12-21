from rest_framework import serializers
from apps.account.models import Session


class SessionSerializer(serializers.ModelSerializer):

    class Meta:
        model = Session
        fields = ["id", "user", "device_name", "device_type", "os", "browser", "ip_address", "location", "last_updated", "is_revoked"]
        read_only_fields = ["id", "user", "device_name", "device_type", "os", "browser", "ip_address", "location", "last_updated", "is_revoked"]
