from celery import shared_task
from .service import ProfileService



@shared_task(bind=True, retry_backoff=3, retry_backoff_max=100, retry_jitter=True, max_retries=3)
def increment_profile_count_task(self, user_id, field_to_increment, count:int = 1):
    try: 
        ProfileService().increment_count(user_id, field_to_increment, count)
        return True

    except Exception as exc: 

        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)