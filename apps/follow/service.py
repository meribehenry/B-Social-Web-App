from apps.follow.pagination import FollowCursorPagination
from apps.follow.serializer import EditFollowSerializer, FollowersSerializer, FollowingSerializer
from core.response import ServiceResponseBuilder
from django.contrib.auth import get_user_model
from apps.user.service import UserService
from apps.user.tasks import increment_profile_count_task
from .models import Follow
from core.pagination import build_pagination_dict
import uuid


User = get_user_model()

class FollowerService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}
    
    def follow_user(self, user_to_follow_id, current_user):
        user_to_follow = UserService().get_user_object(user_to_follow_id)

        if not user_to_follow:
            self.error = self.service_response_builder.not_found_error(message="User not found")
            return self.result, self.error

        if user_to_follow_id == current_user.id:
            self.error = self.service_response_builder.validation_error(message="Cannot follow yourself")
            return self.result, self.error
        
        already_followed = Follow.objects.filter(followed_user_id=user_to_follow.id, follower_id=current_user.id).exists()

        if already_followed:
            self.error = self.service_response_builder.conflict_error("Already following user")
            return self.result, self.error 

        Follow.objects.create(follower_id=current_user.id, followed_user_id=user_to_follow.id)
        increment_profile_count_task.delay(str(current_user.id), "following", count=1)
        increment_profile_count_task.delay(str(user_to_follow.id), "follower", count=1)

        self.result = self.service_response_builder.result(status_code=201, message="Successfully followed user")

        from apps.notification.tasks import create_notification_with_activity_task, notify_online_users_task

        event_id = f"follow:{str(uuid.uuid4())}"
        create_notification_with_activity_task.delay(str(user_to_follow.id), str(current_user.id), "follow")
        notify_online_users_task.delay(str(current_user.id), "follow", event_id, target_user_id=str(user_to_follow.id))

        return self.result, self.error 
    
    
    def unfollow_user(self, user_to_follow_id, current_user):
        user_to_follow = UserService().get_user_object(user_to_follow_id)

        if not user_to_follow:
            self.error = self.service_response_builder.not_found_error(message="User not found")
            return self.result, self.error

        if user_to_follow_id == current_user.id:
            self.error = self.service_response_builder.conflict_error(message="Cannot unfollow yourself")
            return self.result, self.error
        
        following_obj = Follow.objects.filter(followed_user_id=user_to_follow.id, follower_id=current_user.id)

        if not following_obj:
            self.error = self.service_response_builder.conflict_error("You are not following user")
            return self.result, self.error

        following_obj.delete()

        increment_profile_count_task.delay(str(current_user.id), "following", count=-1)
        increment_profile_count_task.delay(str(user_to_follow.id), "follower", count=-1)
        
        self.result = self.service_response_builder.result(status_code=200, message="Successfully unfollowed user")
        return self.result, self.error 


    def get_followers(self, request, current_view_instance, user_id:uuid.UUID):
        user = User.objects.filter(id=user_id).first()
        
        if not user:
            self.error = self.service_response_builder.not_found_error(message="User not found")
            return self.result, self.error

        paginator = FollowCursorPagination()
        serializer_class = None
        queryset = None

        get_ids = request.GET.get("get_ids")

        # For followers
        if not get_ids or get_ids not in {"true", "True"}:
            queryset = user.followers.all()         # followers queryset
            serializer_class = FollowersSerializer

        elif get_ids in {"true", "True"}:
            queryset = user.followers.order_by("-date_created").values_list("follower_id", flat=True) # followers queryset for ids only

        if not get_ids:
            page = paginator.paginate_queryset(queryset, request, view=current_view_instance) 
            
            if page is not None:
                serializer = serializer_class(page, many=True) #type: ignore
                self.result = self.service_response_builder.result(data={"followers":serializer.data}, 
                                                                    pagination=build_pagination_dict(paginator)
                                                                   )
            
            serializer = serializer_class(queryset, many=True) #type: ignore
            return self.result, self.error

        data = [str(user_id) for user_id in queryset]
         
        self.result = self.service_response_builder.result(data={"followers":data})
        return self.result, self.error
    

    def get_following(self, request, current_view_instance, user_id:uuid.UUID):
        user = User.objects.filter(id=user_id).first()

        if not user:
            self.error = self.service_response_builder.not_found_error(message="User not found")
            return self.result, self.error

        paginator = FollowCursorPagination()
        serializer_class = None
        queryset = None

        get_ids = request.GET.get("get_ids")

        # For following

        if not get_ids or get_ids not in {"true", "True"}:
            queryset =  user.following.all()    # following queryset 
            serializer_class = FollowingSerializer

        elif get_ids in {"true", "True"}:
            queryset = user.following.order_by("-date_created").values_list("followed_user_id", flat=True) # following queryset for ids only


        if not get_ids:
            page = paginator.paginate_queryset(queryset, request, view=current_view_instance) 

            if page is not None:
                serializer = serializer_class(page, many=True) # type: ignore
                self.result = self.service_response_builder.result(data={"following":serializer.data}, 
                                                                        pagination=build_pagination_dict(paginator)
                                                                        )
            serializer = serializer_class(queryset, many=True) #type: ignore
                
            return self.result, self.error

        data = [str(user_id) for user_id in queryset]
        self.result = self.service_response_builder.result(data={"following":data})
        return self.result, self.error
        

    def edit_follow(self, followed_user_id, current_user, data):
        followed_user = UserService().get_user_object(followed_user_id)
        
        if not followed_user:
            self.error = self.service_response_builder.not_found_error(message="User not found")
            return self.result, self.error

        if current_user.id == followed_user.id:
            self.error = self.service_response_builder.bad_request_error(message="Invalid request")
            return self.result, self.error

        serializer = EditFollowSerializer(data=data)
        serializer.is_valid()

        already_followed = Follow.objects.filter(followed_user_id=followed_user.id, follower_id=current_user.id).first()

        if not already_followed:
            self.error = self.service_response_builder.not_found_error("You are not following this user")
            return self.result, self.error 
       
        already_followed.allow_notifications = serializer.validated_data.get("allow_notifications")
        already_followed.save(update_fields=["allow_notifications"])

        self.result = self.service_response_builder.result(status_code=201, message="Successfully updated")
        return self.result, self.error 


    def get_followers_ids(self, user, as_string=False, allow_notifications=True):
        if not as_string:
            return user.followers.filter(allow_notifications=allow_notifications).order_by("-date_created").values_list("follower_id", flat=True) # following queryset for ids only

        return [str(x) for x in user.followers.filter(allow_notifications=allow_notifications).order_by("-date_created").values_list("follower_id", flat=True)]


