from datetime import datetime, timedelta, timezone
import time
from redis import RedisError
from rest_framework_simplejwt.tokens import RefreshToken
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
        refresh_token = RefreshToken(refresh_token_str)
        jti = refresh_token["jti"]


        session = Session.objects.create(
            user_id=user_id,
            device_name=f"{ua['browser']} on {ua['os']}",
            device_type=ua['device_type'],
            os=ua['os'],
            browser=ua['browser'],
            ip_address=ip,
            location=location['location'],
            expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            refresh_token_hash=hashlib.sha256(refresh_token_str.encode()).hexdigest(),
            refresh_token_jti=jti
        )

        send_new_login_email_task.delay(user_email, session.id) # type:ignore

        return session


    def get_sessions(self, request, user):
        refresh_token_str = request.COOKIES.get("refresh_token")

        if not refresh_token_str:
            return self.result, self.service_response_builder.not_found_error("Refresh token not found in the request")

        session_id = refresh_token_str.split(".", 1)[0]

        now = datetime.now(timezone.utc) 
        sessions_queryset = Session.objects.exclude(id=session_id).filter(user=user, is_revoked=False, expires_at__gt=now).all()

        data = SessionSerializer(sessions_queryset, many=True).data

        self.result = self.service_response_builder.result(data=data)

        return self.result, self.error


    def revoke_a_session(self, request, session_id, current_user):

        session = Session.objects.filter(id=session_id).first()

        if not session:
            return self.result, self.service_response_builder.not_found_error("Session not found") 

        if session.user_id != current_user.id:
            return self.result, self.service_response_builder.forbidden_error("You cannot perform this action")

        if session.is_revoked or session.expires_at < datetime.now(timezone.utc):
            return self.result, self.service_response_builder.conflict_error("Session is already revoked or expired")
        
        session.is_revoked = True
        session.last_updated = datetime.now(timezone.utc)
        session.save(update_fields=["is_revoked", "last_updated"])

        self.add_session_id_to_redis({str(session_id): session.expires_at.timestamp()})

        self.result = self.service_response_builder.result(message="Session successfully revoked")
        
        return self.result, self.error


    def logout_out_all(self, user, request):
        refresh_token_str = request.headers.get("Cookie")

        if not refresh_token_str:
            return self.result, self.service_response_builder.not_found_error("Refresh token not found in the request")

        session_id = refresh_token_str.split(".")[0].split("=")[1]

        qs = Session.objects.filter(user=user).exclude(id=session_id).all()
        
        ids = qs.values_list("id", "expires_at")
        

        if ids:  
            qs.update(is_revoked=True)
            ids_dict = {str(uid): t.timestamp() for uid, t in ids}

            self.add_session_id_to_redis(ids_dict)
            self.result = self.service_response_builder.result(message="Successfully logged out from every other device")

        else:
            self.error= self.service_response_builder.not_found_error(message="No other session found. You are only logged in on this device")
  
        return self.result, self.error


    def update_last_updated(self, session_id:str):
        return Session.objects.filter(id=session_id).update(last_updated=datetime.now(timezone.utc))

    def revoke_session_for_service(self, session_id:str|list, add_to_redis=True):
        if isinstance(session_id, str):
            session = Session.objects.filter(id=session_id).first()

            if not session:
                return
            
            session.last_updated=datetime.now(timezone.utc)
            session.is_revoked=True
            session.save(update_fields=["last_updated", "is_revoked"])
            
            if add_to_redis:
                self.add_session_id_to_redis({session_id: session.expires_at.timestamp()})

        else:
            sessions = [Session(id=sid, is_revoked=True, last_updated=datetime.now(timezone.utc)) for sid in session_id]
            Session.objects.bulk_update(sessions, fields=["is_revoked", "last_updated"])

            sessions_dict = {}

            for uid, t in Session.objects.filter(ids__in=session_id).values_list("id", "expires_at"):
                sessions_dict[str(uid)] = t.timestamp()

            if add_to_redis:
                self.add_session_id_to_redis(sessions_dict)

    
    def check_if_revoked(self, session_id):
        try:
            r = get_app_redis_client()

            if r.zscore("revoked_sessions", str(session_id)) is not None:
                return True

            # If not in redis check db first to be sure
            session =  Session.objects.filter(id=session_id).first()
            
            if not session or session.is_revoked or session.expires_at < datetime.now(timezone.utc):
                if session:
                    r.zadd("revoked_sessions", {session_id: session.expires_at.timestamp()})

                return True

        except RedisError:
            session =  Session.objects.filter(id=session_id).first()

            if not session or session.is_revoked or session.expires_at < datetime.now(timezone.utc):
                return True

        except Exception:
            pass

        return False
    

    def add_session_id_to_redis(self, id_str:str|dict):
        r = get_app_redis_client()

        if isinstance(id_str, dict):
            r.zadd("revoked_sessions", id_str)
            return

        session=  Session.objects.only("id", "expires_at").filter(id=id_str).first()
        if not session:
            return None
        r.zadd("revoked_sessions", {str(session.id):session.expires_at.timestamp()})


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

    def get_session_model(self):
        return Session