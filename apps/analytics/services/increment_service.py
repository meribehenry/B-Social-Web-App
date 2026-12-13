from redis import RedisError
from core.clients.redis_client import get_analytics_redis_client


INCREMENT_LUA_SCRIPT = """

    local metric_key = KEYS[1]
    local dirty_ids_key = KEYS[2]
    local idempotency_key = KEYS[3]

    if redis.call("EXISTS", idempotency_key) == 1 then
        return 0
    end
    
    local field = ARGV[1]
    local count = ARGV[2]
    local id = ARGV[3]
    local ttl = ARGV[4]


    redis.call("SET", idempotency_key, 1, "EX", ttl)
    redis.call("HINCRBY", metric_key, field, count)
    redis.call("SADD", dirty_ids_key, id)

    return 1

"""

class IncrementService():

    def increment_metrics(self, uid:str, metrics_type:str, field_to_increment:str, idempotency_key:str, count:int=1):

        if metrics_type.lower() not in {"post", "comment"}:
            return("Invalid metrics type. Allowed type ('post', 'comment')")


        allowed_type = (
            {"like", "dislike",  "share", "reply"} if metrics_type.lower() == "comment" 
            else {"like", "dislike", "save", "share", "comment"}
        )

        try:
            if field_to_increment.lower() not in allowed_type:
                raise ValueError(f'Invalid field for {metrics_type} metrics. Allowed field ("like", "dislike", "save", "share", "comment")')

            r = get_analytics_redis_client()

            metric_key = f"{metrics_type}:{uid}:metrics"
            field = f"{field_to_increment}_count"
            dirty_ids = f"analytics:dirty_{metrics_type}_ids"

            r.eval(INCREMENT_LUA_SCRIPT, 3, *[metric_key, dirty_ids, idempotency_key, field, count, uid, 21600])

        except RedisError as exc:
            raise exc

        return True