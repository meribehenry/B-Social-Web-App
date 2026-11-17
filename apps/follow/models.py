from core.model.base_model import BaseModel
from django.db import models
from django.utils import timezone 
from django.conf import settings


class Follow(BaseModel):
    follower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="following")
    followed_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="followers")
    date_created = models.DateTimeField(default=timezone.now, editable=False)
    allow_notifications = models.BooleanField(default=True)


    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["follower", "followed_user"],
                name="unique_follow"
            ),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F("followed_user")),
                name="cannot_follow_self"
            )
        ]