from collections import Counter
from sqlite3 import DatabaseError
from django.db import IntegrityError
from redis.exceptions import RedisError
from apps.analytics.models import  RawEventFallback
from apps.post.service import PostService
from core.clients.redis_client import get_analytics_redis_client
import json


r = get_analytics_redis_client()


REPLAY_LUA_SCRIPT = """

    local batch_dedup = KEYS[1]

    if not redis.call("SET", batch_dedup, 1, "NX", "EX", 86400) then
        return 0
    end

    local operations = cjson.decode(ARGV[1])

    for _, op in ipairs(operations) do
        if op.type == "hincrby" then
            redis.call("HINCRBY", op.key, op.field, tonumber(op.count))
        elseif op.type == "pfadd" then
            redis.call("PFADD", op.key, op.member)
        end
    end

    local dirty_post_info = cjson.decode(ARGV[2])
    local dirty_post_ids = dirty_post_info.ids

    if dirty_post_ids and #dirty_post_ids > 0 then
        redis.call("SADD", dirty_post_info.key, unpack(dirty_post_ids))
    end

    return 1
"""



class PostAnalyticsIngestionReplayService():
    """
    This handles syncing post metrics from backup db table to redis
    """


    def move_post_fallback_data_to_redis(self) -> None|bool|RedisError:

        # Get 200 events from the db
        pending_batches = list(RawEventFallback.objects.filter(processed=False)[:200])

        r = get_analytics_redis_client()    # Initiate a redis client


        replayed_batch_ids = []

        try: 
  
            for b in pending_batches:
                b_id = str(b.id)

                views_count = b.payload.get("views_count")
                clicks_count = b.payload.get("clicks_count")
                is_verified = b.payload.get("is_verified")
                actor_id = b.payload.get("actor_id").split(":")[-1]
                
                unverified_post_ids = set(views_count.keys() | clicks_count.keys())    # Unverified post ids

                # Check if any of the post ids sent is available in the db
                if is_verified:
                    verified_post_ids = PostService().get_post_model().objects.exclude(author_id=actor_id).filter(id__in=unverified_post_ids).values_list("id", flat=True)
                else:
                    verified_post_ids = PostService().get_post_model().objects.filter(id__in=unverified_post_ids).values_list("id", flat=True)
                
                # Skip batch if the post ids aren't in the backend and add the batch id to replayed_batch_ids
                if not verified_post_ids:
                    replayed_batch_ids.append(b_id)
                    continue

                # Convert all the post id to string 
                verified_post_ids = set(str(pid) for pid in verified_post_ids)


                operations = []

                # Record all the views count if the post ids are in verified_post_ids
                for pid, count in views_count.items():
                    if pid not in verified_post_ids:
                        continue

                    # Add operation to increment total_views by x count
                    operations.append(
                        {
                            "type": "hincrby",
                            "count": count,
                            "key": f"post:{pid}:metrics",
                            "field": "total_views"
                        }
                    )

                    # Add operation to add actor_id to a hyperloglog for total_unique_views
                    if actor_id:
                        operations.append({
                                "type": "pfadd",
                                "member": actor_id,
                                "key": f"post:{pid}:total_unique_views"
                            }
                        )

                    # If the actor was authenticated
                    if is_verified:
                        # Add operation to increment verified_total_views by x count

                        operations.append(
                            {
                                "type": "hincrby",
                                "count": count,
                                "key": f"post:{pid}:metrics",
                                "field": "verified_total_views"
                            }
                        )

                        if actor_id:
                            # Add operation to add actor_id to a hyperloglog for verified_total_unique_views
                            operations.append({
                                    "type": "pfadd",
                                    "member": actor_id,
                                    "key": f"post:{pid}:verified_total_unique_views"
                                }
                            )
                    
                # Record all the views count if the post ids are in verified_post_ids
                for pid, count in clicks_count.items():
                    if pid not in verified_post_ids:
                        continue

                    # Add operation to increment total_clicks by x count
                    operations.append(
                        {
                            "type": "hincrby",
                            "count": count,
                            "key": f"post:{pid}:metrics",
                            "field": "total_clicks"
                        }
                    )


                    if actor_id:
                        # Add operation to add actor_id to a hyperloglog for total_unique_clicks
                        operations.append({
                                "type": "pfadd",
                                "member": actor_id,
                                "key": f"post:{pid}:total_unique_clicks"
                            }
                        )


                    # If the actor was authenticated
                    if is_verified:
                        # Add operation to increment total_clicks by x count
                        operations.append(
                            {
                                "type": "hincrby",
                                "count": count,
                                "key": f"post:{pid}:metrics",
                                "field": "verified_total_clicks"
                            }
                        )

                        if actor_id:
                            # Add operation to add actor_id to a hyperloglog for verified_total_unique_clicks
                            operations.append({
                                    "type": "pfadd",
                                    "member": actor_id,
                                    "key": f"post:{pid}:verified_total_unique_clicks"
                                }
                            )

                batch_dedup_key = f"fallback:replayed:{b_id}"   # Create the deduplication key
                r.eval(REPLAY_LUA_SCRIPT, 1, batch_dedup_key, json.dumps(operations), json.dumps({"key": "analytics:dirty_post_ids", "ids":list(verified_post_ids)}))
                replayed_batch_ids.append(str(b.id))
                print(operations)

                if len(replayed_batch_ids) >= 20:
                    RawEventFallback.objects.filter(id__in=replayed_batch_ids).update(processed=True)
                    replayed_batch_ids = []

            if replayed_batch_ids:
                RawEventFallback.objects.filter(id__in=replayed_batch_ids).update(processed=True)
                replayed_batch_ids = []

        except (RedisError, DatabaseError, IntegrityError) as exc:

            # Redis is still down or an error occured
            # If redis is still down the well the batches was not process and would be later after by schedule task
            # If redis fails during operation the lua script guarantees idempotency, so the batch already processed won't be re-recorded
            # Plus the syncing are done in 20s so this task fails only the remaining unprocessed batches would be affect and would also be replayed later on
            raise exc
            
        return True