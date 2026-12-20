from apps.user.service import ProfileService
from django.contrib.auth import get_user_model
from rest_framework import serializers
from apps.report.models import Report



class CreateReportSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(max_length=36)
    report_type = serializers.CharField(max_length=15)
    reason = serializers.CharField(max_length=300)
    target_id = serializers.CharField(max_length=36)

    def validate_report_type(self, value):
        value = value.lower()
        if value not in {"profile", "post", "comment", "reply"}:
            return serializers.ValidationError(f'Invalid report type ({value}), Allowed types ("profile", "post", "comment", "reply")')

        return value

class EditReportSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=36)


    def validate_status(self, value):
        value = value.lower()
        if value not in {"resolved", "dismissed"}:
            return serializers.ValidationError(f'Invalid status ({value}), Allowed types ("resolved", "dismissed")')

        return value

class ReportUserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfileService().get_profile_model()
        fields = ["profile_pic_url", "display_name"]


class ReportUserSerializer(serializers.ModelSerializer):
    profile = ReportUserProfileSerializer(read_only=True)
    class Meta:
        model = get_user_model()
        fields = ["id", "username", "profile"]


class ReportSerializer(serializers.ModelSerializer):
    handled_by = ReportUserSerializer()
    target_url = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = ["id", "report_type", "target_id", "date_created", "status", "handled_by", "reason", "target_url"]


    def get_target_url(self, obj:Report):
        if obj.report_type == Report.ReportType.POST:
            return f"/posts/{obj.target_id}?report_id={obj.id}"
        if obj.report_type == Report.ReportType.COMMENT or obj.report_type == Report.ReportType.REPLY:
            return f"/comments/{obj.target_id}?report_id={obj.id}"
        if obj.report_type == Report.ReportType.PROFILE:
            return f"/users/{obj.target_id}/profile?report_id={obj.id}"
        return "/"