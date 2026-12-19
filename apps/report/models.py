from django.db import models
from core.model.base_model import BaseModel
from django.conf import settings
from django.utils import timezone




class Report(BaseModel):
    class ReportType(models.TextChoices):
        POST = "post", "Post"
        COMMENT = "comment", "Comment"
        REPLY = "reply", "Reply"
        PROFILE = "profile", "Profile"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"
    
    idempotency_key = models.CharField(max_length=36, null=True, blank=True)

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="submitted_reports",
        null=True,
        blank=True
    )

    report_type = models.CharField(max_length=15, default="pending", choices=ReportType.choices)
    target_id = models.CharField(max_length=36)
    reason = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    # Keep boolean if convenient, or derive/sync alongside status
    is_attended_to = models.BooleanField(default=False)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="handled_reports",
    )
    handled_at = models.DateTimeField(null=True, blank=True)
    date_created = models.DateTimeField(auto_now_add=True)

    # class Meta:
    #     indexes = [
    #         models.Index(fields=["report_type", "target_id"]),
    #         models.Index(fields=["status", "created_at"]),
    #     ]

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["idempotency_key", "reporter"],
                name="report_unique_idempotency_key_for_reporter",
            ),
        ]

    def mark_handled(self, staff_user, status=Status.RESOLVED):
        self.status = status
        self.is_attended_to = True
        self.handled_by = staff_user
        self.handled_at = timezone.now()
        self.save(update_fields=["status", "is_attended_to", "handled_by", "handled_at"])
        
