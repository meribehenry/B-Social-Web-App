from django.db import models
from django.conf import settings
from core.model.base_model import BaseModel



class Feedback(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="feedbacks",
    )
    message = models.TextField()
    date_created = models.DateTimeField(auto_now_add=True)