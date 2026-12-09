from django.db import transaction
from rest_framework import status
from apps.follow.service import FollowerService
from apps.notification.filter import ActivityFilter, NotificationFilter
from apps.notification.pagination import NotificationCursorPagination
from apps.notification.serializer import ActivitySerializer, MarkNotificationAsReadSerializer, NotificationSerializer, NotificationUserSerializer
from .models import Activity, Notification
from core.response import ServiceResponseBuilder
from core.clients.redis_client import get_app_redis_client
import json
import time



class NotificationService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def create_notification(self, recipient_id, actor_id, notification_type, info_text=None, post_id=None, comment_id=None, reply_id=None):

        if notification_type not in {"like", "reply", "comment", "follow", "info", "post"}:
            raise ValueError(f"Invalid notification type. Allowed types [like, reply, comment, follow, info, post]")
        
        notification = Notification.objects.create(
                notification_type=notification_type, 
                actor_id=actor_id, 
                recipient_id=recipient_id, 
                info_text=info_text,
                post_id=post_id,
                comment_id=comment_id,
                reply_id=reply_id
            )

        return notification
    

    def create_notification_with_activity(self, recipient_id, actor_id, notification_type, post_id=None, comment_id=None, reply_id=None):
        """
        This creates both notification and activity row in a single transaction.\n
        The 'notification_type' here is also used for the 'activity_type', which does not support 'info' notification type. And the recipient is the 'target_user' column for the activity table 
        """
        if notification_type.lower() not in {"like", "reply", "comment", "follow", "post"}:
            raise ValueError(f"Invalid notification or activity type. Allowed types for [like, reply, comment, follow, post]")
        
        with transaction.atomic():
            self.create_notification(recipient_id, actor_id, notification_type, post_id=post_id, comment_id=comment_id, reply_id=reply_id)
            
            ActivityService().create_activity(actor_id, activity_type=notification_type, post_id=post_id, comment_id=comment_id, reply_id=reply_id, target_user_id=recipient_id)

            return True

        return False

        
    def delete_notification(self, notification_id):
        notification = Notification.objects.filter(id=notification_id).first()

        if not notification:
            self.error = self.service_response_builder.not_found_error(message="Notification not found")
            return self.result, self.error

        notification.delete()

        self.result = self.service_response_builder.result(message="Notification deleted successfully")
        return self.result, self.error
    
    
    def delete_all_notifications(self, current_user):
        notifications = Notification.objects.filter(recipient_id=current_user.id).all()

        if not notifications:
            self.error = self.service_response_builder.not_found_error(message="No notification found")
            return self.result, self.error
        
        notifications.delete()
        
        self.result = self.service_response_builder.result(message="Notifications deleted successfully")
        return self.result, self.error

    
    def mark_notifications_as_read(self, data, current_user):
        serilizer = MarkNotificationAsReadSerializer(data=data)
        serilizer.is_valid(raise_exception=True)

        updated_count = Notification.objects.filter(id__in=serilizer.validated_data.get("notification_ids"), is_read=False).update(is_read=True) 
        unread_count= Notification.objects.filter(recipient_id=current_user.id, is_read=False).count()

        if updated_count == 0:
            self.result = self.service_response_builder.result(message="No notifications marked as read", data={"unread_count":unread_count})
        else:   
            self.result = self.service_response_builder.result(message=f"{updated_count} notifications marked as read", data={"unread_count":unread_count})
        return self.result, self.error    
        
        
    def get_notifications(self, request, current_view_instance, current_user):
        get_activity = request.GET.get("get_activity")

        if get_activity and get_activity.lower() == "true":
            queryset = ActivityService().get_activities_queryest(current_user)
            serializer = ActivitySerializer
            filter = ActivityFilter
            key_name = "activities"
    
        else:
            queryset = Notification.objects.select_related("actor", "recipient").filter(recipient_id=current_user.id).all()
            serializer = NotificationSerializer
            filter = NotificationFilter
            key_name = "notifications"

        
        filterset = filter(request.GET, queryset=queryset, request=request)

        if not filterset.is_valid():
            self.error = {
                "message":"Invalid filter",
                "error":filterset.errors,
                "status_code": status.HTTP_400_BAD_REQUEST
            }
            return self.result, self.error

        queryset = filterset.qs

        paginator = NotificationCursorPagination()
        page = paginator.paginate_queryset(queryset, request, current_view_instance)

        if page is not None:
            self.result = self.service_response_builder.result(data={key_name: serializer(page, many=True).data})
        else:
            self.result = self.service_response_builder.result(data={key_name: serializer(queryset, many=True).data})

        return self.result, self.error
    
    
    def get_notifications_count(self, current_user):
        unread_count = current_user.notifications.filter(is_read=False).count()
        data = {"unread_count": unread_count}

        self.result = self.service_response_builder.result(data=data)
        return self.result, self.error
    

    async def notification_event_stream(self, current_user_id_str, redis_client, last_updated):
        
        pubsub = redis_client.pubsub()
        await pubsub.subscribe(f"user_{current_user_id_str}_notifications")

        try:
            while True:
                message_byte = await pubsub.get_message(ignore_subscribe_messages=True, timeout=15)

                if time.time() - last_updated >= 60:
                    await redis_client.zadd("online_users", {current_user_id_str:time.time()})
                    last_updated = time.time()

                if not message_byte:
                    yield ": heartbeat\n\n"
                    continue

                raw_data = message_byte["data"]
                if isinstance(raw_data, bytes):
                    raw_data = raw_data.decode("utf-8")
                yield f"event: notification\n\ndata: {raw_data}\n\n"


        finally:
            await pubsub.unsubscribe(f"user_notifications_{current_user_id_str}")
            await pubsub.close()
            await redis_client.zrem("online_users", current_user_id_str)


    def notify_online_users(self, actor, message_type, event_id, target_user=None, post_id=None, comment_id=None, reply_id=None):
        if message_type not in {"post", "comment", "reply", "like", "follow"}:
            raise ValueError('Invaild message type. message_type must be either one of the following ("post", "comment", "reply", "like", "follow")')
        
        r = get_app_redis_client()

        actor_data = NotificationUserSerializer(actor).data
        target_user_data = NotificationUserSerializer(target_user).data if target_user else None

        # Create the message
        message = json.dumps({"actor":actor_data, "target_user":target_user_data, "message_type":message_type, "post_id":post_id, "comment_id":comment_id, "reply_id":reply_id})


        # Remove users that are offline (If their last checked in was 90 seconds ago)
        r.zremrangebyscore("online_users", 0, time.time() - 90)

        # First publish it to the recipient before the actor followers
        if target_user:
            self.notify_user_live(r, event_id, str(target_user.id), message)

        actor_followers_ids = FollowerService().get_followers_ids(actor) # Get actor followers ids
        # scores = r..zmscore("online_users", actor_followers_ids)

        pipe = r.pipeline()

        idempotency_key = f"notification:{event_id}"
        exist = r.set(idempotency_key, 1, nx=True, ex=60)  # Set a 60 seconds expiration for the idempotency key

        if not exist:
            return
        BATCH_SIZE = 500

        for i in range(0, len(actor_followers_ids), BATCH_SIZE):
            batch_ids = actor_followers_ids[i : i + BATCH_SIZE]

            # Get actors follower score (This checks if a follower is online)
            for uid in batch_ids:
                pipe.zscore("online_users", str(uid))
            scores = pipe.execute()

            pipe = r.pipeline()

            target_user_id = str(target_user.id) if target_user else None
            
            # Publish the message for each of the actor follower online
            for uid, score in zip(batch_ids, scores):     # type: ignore
                if score is not None:
                    uid_str = str(uid)
                    if not target_user or (target_user and uid_str != target_user_id):  # Avoid sending the message to the target user again if they are also a follower
                        pipe.publish(f"user_{uid_str}_notifications", message)
                        
            pipe.execute()


    def notify_user_live(self, redis_conn, event_id:str, user_id:str, message):
        idempotency_key = f"notification:{event_id}{user_id}"

        exist = redis_conn.set(idempotency_key, 1, nx=True, ex=60)  # Set a 60 seconds expiration for the idempotency key

        if exist:
            score = redis_conn.zscore("online_users", user_id)
            if score is not None:
                redis_conn.publish(f"user_{user_id}_notifications", message)


class ActivityService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def create_activity(self, actor_id, activity_type, post_id=None, comment_id=None, target_user_id=None, reply_id=None):

        if activity_type.lower() not in {"like", "reply", "comment", "follow", "post"}:
            raise ValueError(f"Invalid activity type. Allowed types [like, reply, comment, follow, post]")
        
        return Activity.objects.create(
                activity_type=activity_type, 
                actor_id=actor_id, 
                post_id=post_id,
                comment_id=comment_id,
                target_user_id=target_user_id,
                reply_id=reply_id
            )


    def get_activities_queryest(self, current_user):
        
        return Activity.objects.filter(
            actor_id__in=current_user.following.filter(
                allow_notifications=True
                ).values_list(
                    "followed_user_id", flat=True
                    )
            ).all()      
    
        