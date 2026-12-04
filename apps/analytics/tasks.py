from celery import shared_task
from apps.analytics.services.replay_service import PostAnalyticsIngestionReplayService
from .services.sync_service import CommmentAnalyticsSyncService, DailySiteAnalyticsSyncService, PostAnalyticsSyncService



@shared_task(bind=True, retry_backoff=3, retry_backoff_max=100, retry_jitter=True, max_retries=3)
def sync_post_metrics_from_redis_to_db_task(self):
    try: 
        PostAnalyticsSyncService().sync_post_metrics_to_db()
        return True

    except Exception as exc: 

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