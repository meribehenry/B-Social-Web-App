from django.db import models
from django.db.models import Q
from django.utils import timezone
from core.model.base_model import BaseModel
from django.conf import settings


class Reaction(BaseModel):
    class ReactionType(models.TextChoices):
        LIKE = "like", "Like"
        DISLIKE = "dislike", "Dislike"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name="reactions")
    post = models.ForeignKey("post.Post", on_delete=models.CASCADE, null=True, related_name="reactions")
    comment = models.ForeignKey("comment.Comment", on_delete=models.CASCADE, null=True, related_name="reactions")
    reaction_type = models.CharField(max_length=10, choices=ReactionType.choices)
    date_created = models.DateTimeField(default=timezone.now, editable=False)


    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(post__isnull=False, comment__isnull=True) | Q(post__isnull=True, comment__isnull=False),
                name="exactly_one_target"
            ),

            models.UniqueConstraint(
                fields=["user", "post"],
                condition=Q(post__isnull=False),
                name="unique_post_reaction"
            ),

            models.UniqueConstraint(
                fields=["user", "comment"],
                condition=Q(comment__isnull=False),
                name="unique_comment_reaction"
            )
        ]

        # indexes = [
        #     models.Index(fields=["post", "user"]),
        #     models.Index(fields=["comment", "user"]),
        #     models.Index(fields=["post", "reaction_type"]),
        #     models.Index(fields=["comment", "reaction_type"]),
        #     models.Index(fields=["user", "-date_created"])
        # ]