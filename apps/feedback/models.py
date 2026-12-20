from django.db import models
from django.conf import settings
from core.model.base_model import BaseModel



class Feedback(BaseModel):
    idempotency_key = models.CharField(max_length=36, null=True, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="feedbacks",
    )
    message = models.TextField()
    date_created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["idempotency_key", "user"],
                name="feedback_unique_idempotency_for_user"
            )

        ]