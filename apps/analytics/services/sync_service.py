from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.db import DatabaseError, IntegrityError
from django.db.models import F
from redis.exceptions import RedisError
from apps.analytics.models import CommentAnalytics, DailySiteAnalytics, PostAnalytics
from core.clients.redis_client import get_analytics_redis_client



SYNC_POST_LUA_SCRIPT = """

    local hash_map_key = KEYS[1]

    local hash_map_data = redis.call("HGETALL", hash_map_key)
    redis.call("DEL", hash_map_key)
     
    
    local total_unique_views = redis.call("PFCOUNT", KEYS[2])
    local verified_total_unique_views = redis.call("PFCOUNT", KEYS[3])
    local total_unique_clicks = redis.call("PFCOUNT", KEYS[4])
    local verified_total_unique_clicks = redis.call("PFCOUNT", KEYS[5])

    return {hash_map_data, total_unique_views, verified_total_unique_views, total_unique_clicks, verified_total_unique_clicks}


"""

class PostAnalyticsSyncService():
    """
    This handles syncing post metrics from redis to db
    """


    def sync_post_metrics_to_db(self) -> None|bool|RedisError:
        r = get_analytics_redis_client()

        for _ in range(25):
            
            dirty_post_ids = r.spop("analytics:dirty_post_ids", 20) # type:ignore

            if not dirty_post_ids:
                return None

            dirty_post_ids = [pid.decode("utf-8") if isinstance(pid, bytes) else str(pid) for pid in dirty_post_ids]

            pipe = r.pipeline()

            for uid in dirty_post_ids:

                pipe.eval(SYNC_POST_LUA_SCRIPT, 5, 
                    f"post:{uid}:metrics",
                    f"post:{uid}:total_unique_views",
                    f"post:{uid}:verified_total_unique_views",
                    f"post:{uid}:total_unique_clicks",
                    f"post:{uid}:verified_total_unique_clicks"
                )

            results = pipe.execute()    # List of lists e.g [[list, int, int, int, int], [....], ...]
            
            rollback_data = {}

            post_analytics_pk_map = {
                str(puid): pk 
                for puid, pk in PostAnalytics.objects.filter(post_id__in=dirty_post_ids).values_list("post_id", "pk")
            }

            updates = []
            for index, pid in enumerate(dirty_post_ids):
                raw = results[index]    # Get raw result for this post id

                raw_metrics_data = raw[0]   # Get the hash map data
                total_unique_views = int(raw[1])
                verified_total_unique_views = int(raw[2])
                total_unique_clicks = int(raw[3])
                verified_total_unique_clicks = int(raw[4])

                # Convert the hash map data from a list to python dictionary
                # E.G: [b'like_count',  b'12', b'save_count', b'3', .....] to {"like_count": 12, "save_count": 3, ....}

                metrics_data = {}
                for d in range(0, len(raw_metrics_data), 2):
                    metrics_data[raw_metrics_data[d].decode("utf-8")] = int(raw_metrics_data[d+1].decode("utf-8"))

                # Set the rollback data for this particular post id
                rollback_data[pid] = metrics_data  
                
                # Create a db object for this post id
                updates.append(
                        PostAnalytics(
                        pk=post_analytics_pk_map.get(pid),
                        post_id=pid,
                        total_unique_views=total_unique_views,
                        total_unique_clicks=total_unique_clicks,
                        verified_total_unique_clicks=verified_total_unique_clicks,
                        verified_total_unique_views=verified_total_unique_views,
                        total_views=F("total_views") + metrics_data.get("total_views", 0),
                        total_clicks=F("total_clicks") + metrics_data.get("total_clicks", 0),
                        verified_total_views=F("verified_total_views") + metrics_data.get("verified_total_views", 0),
                        verified_total_clicks=F("verified_total_clicks") + metrics_data.get("verified_total_clicks", 0),
                        like_count=F("like_count") + metrics_data.get("like_count", 0),
                        dislike_count=F("dislike_count") + metrics_data.get("dislike_count", 0),
                        save_count=F("save_count") + metrics_data.get("save_count", 0),
                        share_count=F("share_count") + metrics_data.get("share_count", 0),
                        comment_count=F("comment_count") + metrics_data.get("comment_count", 0),
                        date_updated=datetime.now()
                    )
                )

            if not updates:
                continue

            try:

                PostAnalytics.objects.bulk_update(
                    updates, 
                    [
                    "total_unique_views", "total_unique_clicks", "verified_total_unique_clicks",
                    "verified_total_unique_views", "total_views", "total_clicks", "verified_total_views",
                    "verified_total_clicks", "like_count", "dislike_count", "save_count", "share_count",
                    "comment_count"
                    ],
                    20
                    )
                

            except (DatabaseError, IntegrityError, Exception) as exc:
                pipe = r.pipeline()

                for pid, data in rollback_data.items():
                    for field, count in data.items():
                        pipe.hincrby(f"post:{pid}:metrics", field, count)

                pipe.sadd("analytics:dirty_post_ids", *dirty_post_ids)  
                pipe.execute()

                raise exc

        return True


SYNC_COMMENT_LUA_SCRIPT = """

    local hash_map_key = KEYS[1]

    local hash_map_data = redis.call("HGETALL", hash_map_key)
    redis.call("DEL", hash_map_key)
     
    return hash_map_data

"""

class CommentAnalyticsSyncService():
    """
    This handles syncing comment metrics from redis to db
    """


    def sync_comment_metrics_to_db(self) -> None|bool|RedisError:
        r = get_analytics_redis_client()

        for _ in range(15):

            dirty_comment_ids: list = r.spop("analytics:dirty_comment_ids", 20) # type:ignore

            if not dirty_comment_ids:
                return None

            dirty_comment_ids = [cid.decode("utf-8") if isinstance(cid, bytes) else str(cid) for cid in dirty_comment_ids]
            pipe = r.pipeline()

            for uid in dirty_comment_ids:
                pipe.eval(SYNC_COMMENT_LUA_SCRIPT, 1, f"comment:{uid}:metrics")


            results = pipe.execute()
            rollback_data = {}

            print(f"Dirty comment ids: {dirty_comment_ids}, results: {results}")
            comment_analytics_pk_map = {
                str(cuid): pk
                for cuid, pk in CommentAnalytics.objects.filter(comment_id__in=dirty_comment_ids).values_list("comment_id", "pk")
            }

            updates = []
            for index, cid in enumerate(dirty_comment_ids):
                raw_metrics_data = results[index]
                

                metrics_data = {}
                for d in range(0, len(raw_metrics_data), 2):
                    metrics_data[raw_metrics_data[d].decode("utf-8")] = int(raw_metrics_data[d+1])
                    
                rollback_data[cid] = metrics_data
                print(f"Metrics data for {cid}: {metrics_data}")
                print(f"Comment analytics pk map: {comment_analytics_pk_map}")

                updates.append(
                        CommentAnalytics(
                        pk=comment_analytics_pk_map.get(cid),
                        comment_id=cid,
                        like_count=F("like_count") + metrics_data.get("like_count"),
                        dislike_count=F("dislike_count") + metrics_data.get("dislike_count"),
                        share_count=F("share_count") + metrics_data.get("share_count"),
                        reply_count=F("reply_count") + metrics_data.get("reply_count") 
                    )
                )

            if not updates:
                continue

            try:
                CommentAnalytics.objects.bulk_update(
                    updates, 
                    [
                        "like_count", 
                        "dislike_count", 
                        "share_count", 
                        "reply_count"
                    ],
                    20
                )

            except (DatabaseError, IntegrityError, Exception) as exc:
                pipe = r.pipeline()

                for cid, data in rollback_data.items():
                    for field, count in data.items():
                        pipe.hincrby(f"comment:{cid}:metrics", field, count)

                pipe.sadd("analytics:dirty_comment_ids", *dirty_comment_ids)
                pipe.execute()

                raise exc

        return True


class DailySiteAnalyticsSyncService():
    """
    This handles syncing daily site metrics from redis to db
    """


    def sync_daily_site_metrics_to_db(self) -> None|bool|RedisError:
        User = get_user_model()

        try:
            r = get_analytics_redis_client()
            pipe = r.pipeline()

            yesterday = datetime.today() - timedelta(days=1)
            last_month = datetime.today() - timedelta(days=30)


            pipe.pfcount("unique_visits:all_time")
            pipe.pfcount(f"unique_visits:today:{yesterday.strftime("%d-%m-%Y")}")
            pipe.expire(f"unique_visits:today:{yesterday.strftime("%d-%m-%Y")}", timedelta(days=3))
            
            results = pipe.execute()

            
            dau = User.objects.filter(last_active=yesterday).count()
            mau = User.objects.filter(last_active=last_month).count()
            new_users_count = User.objects.filter(email_verified=True, date_joined=yesterday).count()
            total_users_count = User.objects.filter(email_verified=True, date_joined__lte=yesterday).count()

                
            DailySiteAnalytics.objects.get_or_create(
                    date=yesterday.strftime("%d-%m-%Y"),
                    defaults={
                        "total_unique_visits": int(results[0]),
                        "daily_unique_visits": int(results[1]),
                        "dau": dau,
                        "mau": mau,
                        "new_users": new_users_count,
                        "total_users":total_users_count,
                    }
                )

            
        except (RedisError, DatabaseError, IntegrityError) as exc:
            
            raise exc

        return True