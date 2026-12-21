from datetime import datetime, timedelta, timezone
from celery import shared_task
from core.clients.redis_client import get_app_redis_client
import time


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=5)
def send_new_login_email_task(self, email:str, session_id:str, *args, **kwargs):
    from .service import SessionService

    try:
        SessionService().notify_new_login(email, session_id)

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries  # type: ignore
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=5)
def delete_expired_session_task(self, email:str, session_id:str, *args, **kwargs):
    from .models import Session

    try:
        Session.objects.filter(expires_at__lt=datetime.now(timezone.utc)).delete()

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries  # type: ignore
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=5)
def delete_expired_session_from_redis_sorted_set_task(self, email:str, session_id:str, *args, **kwargs):
    from .models import Session

    try:
        r = get_app_redis_client()
        r.zremrangebyscore("revoked_sessions", 0, time.time() - timedelta(days=30).total_seconds())

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries  # type: ignore
        raise self.retry(exc=exc)