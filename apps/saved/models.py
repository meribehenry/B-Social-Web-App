from django.db import models
from django.utils import timezone
from django.conf import settings
from core.model.base_model import BaseModel


class SavedPost(BaseModel):
    post = models.ForeignKey("post.Post", on_delete=models.CASCADE, related_name="saves")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_posts")
    date_created = models.DateTimeField(default=timezone.now, editable=False)


    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["post", "user"],
                name="unique_save"
            ),
        ]
