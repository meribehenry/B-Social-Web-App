from datetime import datetime, timezone
import json
from .tasks import send_change_role_email_task, send_takedown_email_task, send_change_status_email_task
from django.db import transaction
from apps.comment.serializer import CommentSerializer
from apps.comment.service import CommentReplyService
from apps.moderation.serializer import ChangeRoleSerializer, ChangeStatusSerializer, TakeDownSerializer
from apps.post.serializer import PostSerializer
from apps.post.service import PostService
from apps.report.service import ReportService
from apps.user.service import UserService
from core.email_service import EmailService
from core.response import ServiceResponseBuilder
from django.contrib.auth import get_user_model


User = get_user_model()


class ModerationService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}

    @staticmethod
    def _can_moderate_target_author(actor, target_user) -> bool:
        if actor.role == "admin":
            return True
        if actor.role == "moderator":
            return target_user.role == "user"
        return False
    

    def takedown_post(self, post_id, current_user, report_id=None):
        serializer = TakeDownSerializer(data={"report_id": report_id})
        serializer.is_valid(raise_exception=True)
        report_id = serializer.validated_data.get("report_id", None)

        post = PostService().get_post_model().objects.select_related("author").prefetch_related("medias").filter(id=post_id).first()

        if not post:
            return self.result, self.service_response_builder.not_found_error("Post not found")

        if not self._can_moderate_target_author(current_user, post.author):
            return self.result, self.service_response_builder.forbidden_error(
                "Moderators cannot take down posts authored by moderators or admins."
            )
        
        if current_user.pk == post.author.pk:
            return self.result, self.service_response_builder.bad_request_error("You cannot takedown your post. Try deleting it.")

        post_info = PostSerializer(post).data
        report = None

        try:
            with transaction.atomic():
                post.delete()

                if report_id is not None:
                    Report = ReportService().get_report_model()
                    report = Report.objects.filter(id=report_id).first()

                    if report:
                        report.mark_handled(current_user)

            # send takedown email
            send_takedown_email_task.delay(post.author.email, "post", post_info, report.reason if report is not None else report) # type:ignore
            self.result = self.service_response_builder.result(message="Post successfully removed")


        except Exception:
            self.error = self.service_response_builder.internal_server_error(
            message="Could not takedown post. Please try again"
            )

        return self.result, self.error


    def takedown_comment_or_reply(self, comment_id, current_user, report_id=None):
        serializer = TakeDownSerializer(data={"report_id": report_id})
        serializer.is_valid(raise_exception=True)
        report_id = serializer.validated_data.get("report_id", None)
        print(report_id)

        
        comment = CommentReplyService().get_comment_model().objects.filter(id=comment_id).first()

        if not comment:
            return self.result, self.service_response_builder.not_found_error("Comment or reply not found")

        name = "comment" if not comment.parent else "reply"

        if not self._can_moderate_target_author(current_user, comment.author):
            return self.result, self.service_response_builder.forbidden_error(
                f"Moderators cannot take down {name} authored by moderators or admins."
            )

        if current_user.pk == comment.author.pk:
            return self.result, self.service_response_builder.bad_request_error("You cannot takedown your comment. Try deleting it.")

        comment_info = CommentSerializer(comment).data

        report = None
        try:
            with transaction.atomic():
                comment.delete()

                if report_id is not None:
                    Report = ReportService().get_report_model()
                    report = Report.objects.filter(id=report_id).first()
                    print(report)

                    if report:
                        report.mark_handled(current_user)

            # send takedown email
            send_takedown_email_task.delay(comment.author.email, name, comment_info, report.reason if report is not None else report) # type:ignore

            self.result = self.service_response_builder.result(message="Comment successfully removed")

        except Exception:
            self.error = self.service_response_builder.internal_server_error(
            message=f"Could not takedown {name}. Please try again"
            )

        return self.result, self.error

    
    def change_user_status(self, user_id, current_user, data, report_id=None):
        data["report_id"] = report_id

        serializer = ChangeStatusSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        status = serializer.validated_data.get("status").lower()
        report_id = serializer.validated_data.get("report_id", None)
        print(serializer.validated_data)
        print(report_id)

        user_to_suspend = User.objects.filter(id=user_id).first()
        print(current_user.role, current_user.profile.display_name)
        if not user_to_suspend:
            return self.result, self.service_response_builder.not_found_error("User not found")

        if current_user.role != "admin" and current_user.role != "moderator":
            return self.result, self.service_response_builder.forbidden_error("You do not have permission to perform this action")

        if current_user.id == user_to_suspend.id:
            return self.result, self.service_response_builder.bad_request_error("You cannot change your own status.")

        if current_user.role == "moderator" and user_to_suspend.role != "user":
            return self.result, self.service_response_builder.forbidden_error(
                "Moderators can only suspend or unsuspend regular users."
            )

        if user_to_suspend.status == status:
            return self.result, self.service_response_builder.validation_error("User already has this status")

        try:
            report = None
            print("KKKKKk")
            with transaction.atomic():

                if report_id is not None:
                    Report = ReportService().get_report_model()
                    report = Report.objects.filter(id=report_id).first()

                    if report:
                        report.mark_handled(current_user)
                        print("PPPRPRP")

                if status == "suspended":
                    print(report.reason if report is not None else None)
                    UserService().change_status(
                    user_to_suspend, 
                    status, 
                    is_active=False,
                    suspended_at=datetime.now(timezone.utc),
                    suspension_reason=report.reason if report is not None else None
                    )
                    print("kfkfkkf")
                
                else:
                    UserService().change_status(
                    user_to_suspend, 
                    status, 
                    is_active=True,
                    suspended_at=None,
                    suspension_reason=None
                    )

                # send suspend email
                send_change_status_email_task.delay(user_to_suspend.email, status, report.reason if report is not None else report ) # type:ignore  
                self.result = self.service_response_builder.result(message="Status successfully changed")


        except Exception:
            self.error = self.service_response_builder.internal_server_error(
            message=f"Could not change user status. Please try again"
            )

        return self.result, self.error


    def assign_role(self, user_id, current_user, data):
        serializer = ChangeRoleSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        role = serializer.validated_data.get("role").lower()

        user_to_change = User.objects.filter(id=user_id).first()

        if not user_to_change:
            return self.result, self.service_response_builder.not_found_error("User not found")

        if current_user.role != "admin":
            return self.result, self.service_response_builder.forbidden_error("Only admins can assign role")

        if current_user.pk == user_to_change.pk:
            return self.result, self.service_response_builder.bad_request_error("You cannot change your own role.")

        if user_to_change.role == role:
            return self.result, self.service_response_builder.validation_error("User already has this role")

        UserService().change_role(user_to_change, role)
        send_change_role_email_task.delay(user_to_change.email, role) # type:ignore

        self.result = self.service_response_builder.result(message="Successfully change user role")

        return self.result, self.error


    def notify_resource_takedown(self, email:str, resource_type:str, resource_info:dict, reason:str|None=None):
        if resource_type not in {"post", "comment", "reply"}:
            raise ValueError("Invalid resource type. Can be either post, comment or reply")
        
        resource_type = resource_type.lower()
        template_name = f"{resource_type}_takedown.html" if resource_type != "reply" else "comment_takedown.html"
        values = {
            resource_type: resource_info,
            "reason": reason
        }
        subject = f"Your {resource_type} was removed "
        EmailService().send_email(email, values, subject, template_name, )


    def notify_status_change(self, email:str, status:str, reason:str|None=None):
    
        template_name = f"change_status.html"
        values = {
            "status": status,
            "reason": reason 
        }
        subject = "Your status has changed"
        EmailService().send_email(email, values, subject, template_name, )


    def notify_role_change(self, email:str, role:str):
        
        template_name = f"change_role.html"
        values = {
            "role": role,
        }
        subject = "Your role has changed"
        EmailService().send_email(email, values, subject, template_name, )