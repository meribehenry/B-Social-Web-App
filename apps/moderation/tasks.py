from celery import shared_task


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=5)
def send_takedown_email_task(self, email:str, resource_type:str, resource_info:dict, reason:str|None=None, *args, **kwargs):
    from .service import ModerationService

    try:
        ModerationService().notify_resource_takedown(email, resource_type, resource_info, reason=reason)

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries  # type: ignore
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=5)
def send_change_status_email_task(self, email:str, status:str, reason:str|None=None, *args, **kwargs):
    from .service import ModerationService

    try:
        ModerationService().notify_status_change(email, status, reason=reason)

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries  # type: ignore
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=5)
def send_change_role_email_task(self, email:str, role:str, reason:str|None=None, *args, **kwargs):
    from .service import ModerationService

    try:
        ModerationService().notify_role_change(email, role, reason=reason)

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries  # type: ignore
        raise self.retry(exc=exc)