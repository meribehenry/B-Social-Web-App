from celery import shared_task


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=5)
def send_new_login_email_task(self, email:str, session_id:str, *args, **kwargs):
    from .service import SessionService

    try:
        SessionService().notify_new_login(email, session_id)

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries  # type: ignore
        raise self.retry(exc=exc)
