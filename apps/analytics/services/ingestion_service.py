from collections import Counter
from datetime import datetime, timezone
from redis.exceptions import RedisError
from rest_framework import status
from apps.analytics.models import RawEventFallback
from apps.post.service import PostService
from core.response import ServiceResponseBuilder
from ..serializer import IngestionSerializer
from core.clients.redis_client import get_analytics_redis_client
from core.user_identity import get_user_identity



class IngestionService():
    """
    This handles the recording of post views and post clicks events 
    """

    def __init__(self) -> None:
        self.error = {}
        self.result = {}
        self.service_response_builder = ServiceResponseBuilder()


    def record_post_event(self, request, data):
        user_id = get_user_identity(request)
        is_verified = False if user_id.startswith("anon") else True

        serializer = IngestionSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        batch_id, client_timestamp, views, clicks = (
            serializer.validated_data.get("batch_id"),
            serializer.validated_data.get("time_sent", datetime.now(timezone.utc)),
            serializer.validated_data.get("views"),
            serializer.validated_data.get("clicks")
        )
        client_timestamp = datetime.now(timezone.utc) if client_timestamp is None else client_timestamp
        views_count, clicks_count = Counter(views), Counter(clicks)
        unverified_post_ids = set(views_count.keys() | clicks_count.keys())    # Unverified post ids

        # Get the correct post ids from db by checking if any
        verified_post_ids = set(PostService().get_post_model().objects.exclude(author_id=request.user.id).filter(
            id__in=unverified_post_ids).values_list("id", flat=True)) if request.user.is_authenticated else set(
                
                PostService().get_post_model().objects.filter(
                    id__in=unverified_post_ids).values_list("id", flat=True)
                )
        # verified_post_ids= set(PostService().get_post_model().objects.only("id").filter(id__in=unverified_post_ids).values_list("id", "author_id"))

        
        if not verified_post_ids:
            return self.result, self.error

        verified_post_ids = set(str(pid) for pid in verified_post_ids)
        
        r = get_analytics_redis_client()

        try: 
            pipe = r.pipeline(transaction=True)


            for pid, count in views_count.items():
                if pid not in verified_post_ids:
                    continue

                pipe.pfadd(f"post:{pid}:total_unique_views", user_id)
                pipe.hincrby(f"post:{pid}:metrics", "total_views", count)

                if is_verified:
                    pipe.pfadd(f"post:{pid}:verified_total_unique_views", user_id)
                    pipe.hincrby(f"post:{pid}:metrics", "verified_total_views", count)
                

            for pid, count in clicks_count.items():
                if pid not in verified_post_ids:
                    continue

                pipe.pfadd(f"post:{pid}:total_unique_clicks", user_id)
                pipe.hincrby(f"post:{pid}:metrics", "total_clicks", count)

                if is_verified:
                    pipe.pfadd(f"post:{pid}:verified_total_unique_clicks", user_id)
                    pipe.hincrby(f"post:{pid}:metrics", "verified_total_clicks", count)

            pipe.sadd("analytics:dirty_post_ids", *verified_post_ids)
            pipe.execute()


        except RedisError:
            RawEventFallback.objects.get_or_create(
                batch_id=batch_id, 
                defaults={
                    "payload":{
                        "views_count":views_count,
                        "clicks_count":clicks_count,
                        "actor_id": user_id,
                        "is_verified": is_verified,
                    },
                    "client_timestamp": client_timestamp
                }
            )

        self.result = self.service_response_builder.result(
                status_code=status.HTTP_202_ACCEPTED
            )

        return self.result, self.error