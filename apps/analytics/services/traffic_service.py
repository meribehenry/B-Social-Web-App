from datetime import datetime
from redis.exceptions import RedisError
from rest_framework import status
from core.response import ServiceResponseBuilder
from core.clients.redis_client import get_analytics_redis_client
from core.user_identity import get_user_identity



class SiteTrafficService():
    """
    This handles the recording of views and clicks events 
    """
    def __init__(self) -> None:
        self.error = {}
        self.result = {}
        self.service_response_builder = ServiceResponseBuilder()



    def record_site_event(self, request):
        user_identity = get_user_identity(request, use_ip=True)

        today = datetime.today().strftime("%d-%m-%Y")

        try:
            
            r = get_analytics_redis_client()
            pipe = r.pipeline(transaction=True)

            daily_unique_visit_key = f"unique_visits:today:{today}"

            pipe.pfadd(daily_unique_visit_key, user_identity)
            pipe.pfadd("unique_visits:all_time", user_identity)

            pipe.execute()


        except RedisError:
            # If redis fails the we ignore the request
            # Saving to db could have been an option 
            # But if we do that and later the user comes again and redis is alive, we would count two visists for today or all time and at midnight
            # This makes the recording inconsistent by over counting 
            pass

        self.result = self.service_response_builder.result(
                status_code=status.HTTP_202_ACCEPTED
            )

        return self.result, self.error