from django.db import models
from core.model.base_model import BaseModel
from django.conf import settings



class Notification(BaseModel):
    NOTIFICATION_TYPES = (
        ('like', 'Like'),
        ('follow', 'Follow'),
        ('comment', 'Comment'),
        ('reply', 'Reply'),
        ('post', 'New Post'),
        ('info', 'System Info'),
    )

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_notifications')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=10, choices=NOTIFICATION_TYPES)
   
    # Optional context fields (Nullable)
    post = models.ForeignKey('post.Post', on_delete=models.SET_NULL, null=True, blank=True, related_name="post_notifications")
    comment = models.ForeignKey('comment.Comment', on_delete=models.SET_NULL, null=True, blank=True, related_name="comment_notifications")
    reply = models.ForeignKey('comment.Comment', on_delete=models.SET_NULL, null=True, blank=True, related_name="reply_notifications")

   
    # Generic info message (used for your 'info' type or fallback descriptions)
    info_text = models.CharField(max_length=255, null=True, blank=True)
   
    is_read = models.BooleanField(default=False)
    date_created = models.DateTimeField(auto_now_add=True)

    # class Meta:
    #     ordering = ['-date_created']
    #     indexes = [
    #         models.Index(fields=["recipient", "-date_created"])
    #     ]



class Activity(BaseModel):
    ACTIVITY_TYPES = (
        ('like', 'Like'),
        ('follow', 'Follow'),
        ('comment', 'Comment'),
        ('reply', 'Reply'),
        ('post', 'New Post'),
    )

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activities")
    activity_type = models.CharField(max_length=10, choices=ACTIVITY_TYPES)
   
    # Optional context fields (Nullable)
    post = models.ForeignKey('post.Post', on_delete=models.SET_NULL, null=True, blank=True, related_name="post_activities")
    comment = models.ForeignKey('comment.Comment', on_delete=models.SET_NULL, null=True, blank=True, related_name="comment_activities")
    reply = models.ForeignKey('comment.Comment', on_delete=models.SET_NULL, null=True, blank=True, related_name="reply_activities")
    target_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="activities_about_me")
 
    # text = models.CharField(max_length=255, null=True, blank=True)
   
    date_created = models.DateTimeField(auto_now_add=True)

    # class Meta:
    #     ordering = ['-date_created']
    #     indexes = [
    #         models.Index(fields=["actor", "-date_created"])
    #     ]