from django.db import models
from django.conf import settings


class Feedback(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="feedbacks",
    )
    message = models.TextField()
    date_created = models.DateTimeField(auto_now_add=True)