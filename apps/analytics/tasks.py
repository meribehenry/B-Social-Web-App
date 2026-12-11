from celery import shared_task
from apps.analytics.services.replay_service import PostAnalyticsIngestionReplayService
from .services.sync_service import CommmentAnalyticsSyncService, DailySiteAnalyticsSyncService, PostAnalyticsSyncService
from .services.increment_service import IncrementService



@shared_task(bind=True, retry_backoff=3, retry_backoff_max=100, retry_jitter=True, max_retries=3)
def sync_post_metrics_from_redis_to_db_task(self):
    try: 
        print("Syncing post metrics from redis to db")
        PostAnalyticsSyncService().sync_post_metrics_to_db()
        print("Syncing post metrics from redis to db completed")
        return True

    except Exception as exc: 
        print(f"Error in sync_post_metrics_from_redis_to_db_task: {exc}")

        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)



@shared_task(bind=True, retry_backoff=3, retry_backoff_max=100, retry_jitter=True, max_retries=3)
def sync_comment_metrics_from_redis_to_db_task(self):
    try: 
        CommmentAnalyticsSyncService().sync_comment_metrics_to_db()
        return True

    except Exception as exc: 

        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=5, retry_backoff_max=100, retry_jitter=True, max_retries=6)
def sync_site_metrics_from_redis_to_db_task(self):
    try: 
        DailySiteAnalyticsSyncService().sync_daily_site_metrics_to_db()
        return True

    except Exception as exc: 

        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=10, retry_backoff_max=100, retry_jitter=True, max_retries=3)
def move_post_fallback_data_to_redis_task(self):
    try: 
        PostAnalyticsIngestionReplayService().move_post_fallback_data_to_redis()
        return True

    except Exception as exc: 

        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=10, retry_backoff_max=100, retry_jitter=True, max_retries=3)
def increment_metrics_task(self, uid:str, metrics_type:str, field_to_increment:str, idempotency_key:str, count:int=1):
    """
    uid: str -> Either post id or comment id \n
    metrics_type: str -> Either post or comment \n
    field_to_increment: str -> Either ("like", "dislike", "save", "share", "comment") for post and ("like", "dislike",  "share", "reply") for comment \n
    idempotency_key: str -> uuid \n
    count: int
    """
    try: 
        IncrementService().increment_metrics(uid, metrics_type, field_to_increment, idempotency_key, count)
        return True

    except Exception as exc: 

        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)