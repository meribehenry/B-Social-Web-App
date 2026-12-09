from celery import shared_task
from django.contrib.auth import get_user_model
from apps.user.models import User
from .service import ActivityService, NotificationService


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=4)
def create_activity_task(self, actor_id, activity_type, post_id=None, comment_id=None, target_user_id=None, *args, **kwargs):
    try:
        ActivityService().create_activity(
                activity_type=activity_type, 
                actor_id=actor_id, 
                post_id=post_id,
                comment_id=comment_id,
                target_user_id=target_user_id
            )
    
    except Exception as exc:
        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=4)
def create_notification_task(self, recipient_id, actor_id, notification_type, info_text=None, post_id=None, comment_id=None):

    try:

        NotificationService().create_notification(
                recipient_id=recipient_id,
                actor_id=actor_id,
                notification_type=notification_type,
                info_text=info_text,
                post_id=post_id,
                comment_id=comment_id
            )
    
    except Exception as exc:
        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=2, retry_backoff_max=300, retry_jitter=True, max_retries=4)
def create_notification_with_activity_task(self, recipient_id, actor_id, notification_type, post_id=None, comment_id=None, reply_id=None):


    try:
        NotificationService().create_notification_with_activity(
                recipient_id, 
                actor_id, 
                notification_type, 
                post_id, 
                comment_id, 
                reply_id
            )
    
    except Exception as exc:
        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=5, retry_backoff_max=100, retry_jitter=True, max_retries=3)
def notify_online_users_task(self, actor_id, message_type, event_id, target_user_id=None, post_id=None, comment_id=None, reply_id=None):
    actor = get_user_model().objects.filter(id=actor_id).first()
    target_user = get_user_model().objects.filter(id=target_user_id).first() if target_user_id else None
    try:
        
        NotificationService().notify_online_users(
            actor, 
            message_type, 
            target_user=target_user, 
            post_id=post_id, 
            comment_id=comment_id, 
            reply_id=reply_id,
            event_id=event_id
        )

    except Exception as exc:
        retries_left = self.max_retries - self.request.retries # type: ignore
        # logger.info(f"Retrying.....")
        raise self.retry(exc=exc)