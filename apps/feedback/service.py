from rest_framework import status
from apps.feedback.models import Feedback
from apps.feedback.serializer import CreateFeedbackSerializer, FeedbackSerializer
from core.pagination import DynamicCursorPagination
from core.response import ServiceResponseBuilder



class FeedbackService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}

    def create_feedback(self, data, current_user):
        serializer = CreateFeedbackSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        idempotency_key = serializer.validated_data.get("idempotency_key")
        message = serializer.validated_data.get("message")

        
        _, created = Feedback.objects.get_or_create(
            idempotency_key=idempotency_key, 
            defaults= {
                "message": message, 
                "user":current_user
                }
        )

        if not created:
            return self.result, self.service_response_builder.conflict_error("Feedback already submitted")
        
        self.result = self.service_response_builder.result(message="Feedback submitted successfully", status_code=status.HTTP_201_CREATED)

        return self.result, self.error


    def view_feedbacks(self, request, current_view_instance):
        feedback_queryset = Feedback.objects.all()

        paginator = DynamicCursorPagination()

        page = paginator.paginate_queryset(queryset=feedback_queryset, request=request, view=current_view_instance)

        if page is not None:
            data = FeedbackSerializer(page, many=True).data
        else:
            data = FeedbackSerializer(feedback_queryset, many=True).data

        
        self.result = self.service_response_builder.result(data={"feedbacks": data}, pagination=paginator.build_pagination_dict())

        return self.result, self.error
    
    
