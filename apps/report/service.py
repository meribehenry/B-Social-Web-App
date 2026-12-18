from rest_framework import status
from apps.report.filter import ReportFilter
from apps.report.models import Report
from apps.report.pagination import ReportCursorPagination
from apps.report.serializer import CreateReportSerializer, EditReportSerializer, ReportSerializer
from core.response import ServiceResponseBuilder



class ReportService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def create_report(self, data, current_user):
        serializer = CreateReportSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        idempotency_key = serializer.validated_data.get("idempotency_key")
        report_type = serializer.validated_data.get("report_type")
        target_id = serializer.validated_data.get("target_id")
        reason = serializer.validated_data.get("reason")

        _, created = Report.objects.get_or_create(
            idempotency_key=idempotency_key,
            reporter=current_user,
            defaults={
                "report_type": report_type,
                "target_id": target_id,
                "reason": reason
            }
        )

        if not created:
            return self.result, self.service_response_builder.conflict_error("Already made the report")

        self.service_response_builder.result(message="Report submitted successfully", status_code=status.HTTP_201_CREATED)

        return self.result, self.error


    def view_reports(self, request, current_view_instance):
        
        queryset = Report.objects.all()

        filterset = ReportFilter(request.GET, queryset=queryset, request=request)
        if not filterset.is_valid():
            self.error = {
                "message": "Invalid filter", 
                "error": filterset.errors,
                "status_code": status.HTTP_400_BAD_REQUEST
                }
            return self.result, self.error
        
        queryset = filterset.qs

        paginator = ReportCursorPagination()
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=current_view_instance)

        if page is not None:
            data = ReportSerializer(page, many=True).data
        else:
            data = ReportSerializer(queryset, many=True).data

        self.result = self.service_response_builder.result(data={"reports": data}, pagination=paginator.build_pagination_dict())
        return self.result, self.error


    def edit_report(self, report_id, data, current_user):
        report = Report.objects.filter(id=report_id).first()
        if not report:
            return self.result, self.service_response_builder.not_found_error("Report not found")
        
        serializer = EditReportSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        report.mark_handled(current_user, serializer.validated_data.get("status"))

        return self.service_response_builder.result(message=f"Report status changed to {status}"), self.error


    def get_report_model(self):
        return Report
