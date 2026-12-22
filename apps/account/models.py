from django.db import models
from django.utils import timezone
from core.model.base_model import BaseModel
from django.conf import settings


class Session(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessions")
    refresh_token_hash = models.CharField(max_length=100, unique=True)
    refresh_token_jti = models.CharField(max_length=255, unique=True, null=True, blank=True)
    device_name = models.CharField(max_length=100)
    device_type = models.CharField(max_length=100)
    os = models.CharField(max_length=100)
    browser = models.CharField(max_length=100)
    ip_address = models.CharField(max_length=20)
    location = models.CharField(max_length=100)
    is_revoked = models.BooleanField(default=False)
    date_created = models.DateTimeField(default=timezone.now, editable=False)
    last_updated = models.DateTimeField(default=timezone.now) 
    expires_at = models.DateTimeField()