from datetime import datetime, timedelta, timezone
from django.db.models import Q
from redis import RedisError
from apps.account.serializer import SessionSerializer
from apps.account.tasks import send_new_login_email_task
from core.email_service import EmailService
from .models import Session
from core.response import ServiceResponseBuilder
from core import utils as u
from core.clients.redis_client import get_app_redis_client
import hashlib



class SessionService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def create_session(self, user_id, user_email, request, refresh_token_str):
        ua = u.parse_user_agent(request.headers.get("User-Agent"))
        ip = u.get_client_ip(request)
        location = u.geo_lookup(ip)


        session = Session.objects.create(
            user_id=user_id,
            device_name=f"{ua['browser']} on {ua['os']}",
            device_type=ua['device_type'],
            os=ua['os'],
            browser=ua['browser'],
            ip_address=ip,
            location=location['location'],
            expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            refresh_token_hash=hashlib.sha256(refresh_token_str.encode()).hexdigest()
        )

        send_new_login_email_task.delay(user_email, session.id) # type:ignore

        return session


    def get_sessions(self, user):
        now = datetime.now(timezone.utc) 
        sessions_queryset = Session.objects.filter(Q(is_revoked=False) | Q(expired_at__gt=now), user=user).all()

        data = SessionSerializer(sessions_queryset).data

        self.result = self.service_response_builder.result(data=data)

        return self.result, self.error


    def revoke_a_session(self, session_id, current_user):
        session = Session.objects.filter(id=session_id, user=current_user).first()

        if not session:
            return self.result, self.service_response_builder.not_found_error("Session not found") 

        if session.user != current_user:
            return self.result, self.service_response_builder.forbidden_error("You cannot perform this action")
        
        session.is_revoked = True
        session.last_updated = datetime.now(timezone.utc)
        session.save(update_fields=["is_revoked", "last_updated"])

        self.add_session_id_to_redis(session_id)

        self.result = self.service_response_builder.result(message="Session successfully revoked")
        
        return self.result, self.error


    def logout_out_all(self, user, request):
        refresh_token_str = request.cookies.get("refresh_token").split(".")[1]

        qs = Session.objects.filter(user=user).exclude(refresh_token_hash=hashlib.sha256(refresh_token_str))
        
        ids = list(qs.values_list("id", flat=True))

        if ids:
            qs.update(is_revoked=True)

            self.add_session_id_to_redis(ids)
            self.result = self.service_response_builder.result(message="Successfully logged out from every other device")

        else:
            self.error= self.service_response_builder.not_found_error(message="No other session found. You are only logged in on this device")
  
        return self.result, self.error
    

    def check_if_revoked(self, session_id):
        try:
            r = get_app_redis_client()
            return r.sismember("revoked_sessions", str(session_id)) 

        except RedisError:
            session =  Session.objects.filter(id=session_id).first()

            if not session or session.is_revoked or session.expires_at < datetime.now(timezone.utc): 
                return True

        except Exception:
            pass

        return False
    

    def add_session_id_to_redis(self, id_str:str|list):
        r = get_app_redis_client()

        if isinstance(id_str, list):
            r.sadd("revoked_sessions", *[str(uid) for uid in id_str])

        r.sadd("revoked_sessions", id_str)

    def notify_new_login(self, email, session_id):

        session = Session.objects.filter(id=session_id).first()

        if not session:
            return
                        
        template_name = f"moderation/templates/new_login.html"

        values = {
            "device_name": session.device_name,
            "location": session.location,
            "time": session.date_created,
            "revoke_url": f"/account/sessions/{str(session.id)}"
        }

        subject = "New login"
        EmailService().send_email(email, values, subject, template_name, )





