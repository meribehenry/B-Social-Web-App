from django.db import models
from django.utils import timezone
from core.model.base_model import BaseModel


class PostAnalytics(BaseModel):
    post = models.OneToOneField("post.Post", on_delete=models.CASCADE, related_name="analytics")
    user = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="post_analytics", null=True, blank=True)

    # Views
    total_views = models.PositiveIntegerField(default=0)
    verified_total_views = models.PositiveIntegerField(default=0)
    total_unique_views = models.PositiveIntegerField(default=0)
    verified_total_unique_views = models.PositiveIntegerField(default=0)

    # Clicks
    total_clicks = models.PositiveIntegerField(default=0)
    verified_total_clicks = models.PositiveIntegerField(default=0)
    total_unique_clicks = models.PositiveIntegerField(default=0)
    verified_total_unique_clicks = models.PositiveIntegerField(default=0)

    # Counts
    like_count = models.PositiveIntegerField(default=0)
    dislike_count = models.PositiveIntegerField(default=0)
    comment_count = models.PositiveIntegerField(default=0)
    save_count = models.PositiveIntegerField(default=0)
    share_count = models.PositiveIntegerField(default=0)

    date_updated = models.DateTimeField(default=timezone.now)



class CommentAnalytics(BaseModel):
    comment = models.OneToOneField("comment.Comment", on_delete=models.CASCADE, related_name="analytics")
    user = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="comment_analytics", null=True, blank=True)

    # Counts
    like_count = models.PositiveIntegerField(default=0)
    dislike_count = models.PositiveIntegerField(default=0)
    reply_count = models.PositiveIntegerField(default=0)
    share_count = models.PositiveIntegerField(default=0)

    date_updated = models.DateTimeField(default=timezone.now)


class DailySiteAnalytics(BaseModel):
    # Visits
    total_unique_visits = models.PositiveIntegerField(default=0)
    daily_unique_visits = models.PositiveIntegerField(default=0)

    # Activeness
    dau = models.PositiveIntegerField(default=0, help_text="Daily Active Users")
    mau = models.PositiveIntegerField(default=0, help_text="Monthly Active Users")
    new_users = models.PositiveIntegerField(default=0)
    total_users = models.PositiveIntegerField(default=0)

    date = models.DateField(unique=True)


class RawEventFallback(BaseModel):
    batch_id = models.CharField(max_length=36, unique=True)
    payload = models.JSONField()
    client_timestamp = models.DateTimeField()
    date_created = models.DateTimeField(default=timezone.now)
    processed = models.BooleanField(default=False)

    

