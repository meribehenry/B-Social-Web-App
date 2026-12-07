from core.model.base_model import BaseModel
from django.db import models
from django.utils import timezone 
from django.conf import settings


class Comment(BaseModel):
    idempotency_key = models.CharField(max_length=36, null=True, blank=True)
    content = models.CharField(max_length=500)
    date_created = models.DateTimeField(default=timezone.now, editable=False)
    date_edited = models.DateTimeField(null=True, blank=True)
    is_edited = models.BooleanField(default=False)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    post = models.ForeignKey("post.Post", on_delete=models.CASCADE, related_name="comments", null=True, blank=True)
    parent = models.ForeignKey("self", on_delete=models.CASCADE, related_name="replies", null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["idempotency_key", "author"],
                name="comment_unique_idempotency_key_for_author",
            ),
        ]

