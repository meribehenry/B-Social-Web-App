from apps.reaction.models import Reaction
from apps.reaction.serializer import ToggleReactionSerializer
from core.response import ServiceResponseBuilder
from apps.post.service import PostService
from apps.analytics.tasks import increment_metrics_task
from apps.comment.service import CommentReplyService
import uuid


Post = PostService().get_post_model()
Comment = CommentReplyService().get_comment_model()



class PostReactionService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def toggle_reaction(self, post_id, current_user, data):
        serializer = ToggleReactionSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        reaction_type = serializer.validated_data.get("reaction_type")

        post = Post.objects.filter(id=post_id).first()
        initial_reaction = False

        if not post:
            return self.result, self.service_response_builder.not_found_error(message="Post not found")

        post_reaction = Reaction.objects.filter(post_id=post.id, user_id=current_user.id).first()

        if post_reaction is None:
            post_reaction = Reaction.objects.create(reaction_type=reaction_type, post_id=post.id, user_id=current_user.id)

            increment_metrics_task.delay(str(post.id), "post", reaction_type, str(uuid.uuid4()), count=1)

            self.result = self.service_response_builder.result(f"Post {reaction_type}d", status_code=201)
            initial_reaction = True

        else:
            if post_reaction.reaction_type == reaction_type:
                self.error = self.service_response_builder.conflict_error(f"Post already {reaction_type}d")
                return self.result, self.error

            post_reaction.reaction_type = reaction_type
            post_reaction.save(update_fields=["reaction_type"])

            if reaction_type == "like":
                increment_metrics_task.delay(str(post.id), "post", "like", str(uuid.uuid4()), count=1)
                increment_metrics_task.delay(str(post.id), "post", "dislike", str(uuid.uuid4()), count=-1)

            else:
                increment_metrics_task.delay(str(post.id), "post", "like", str(uuid.uuid4()), count=-1)
                increment_metrics_task.delay(str(post.id), "post", "dislike", str(uuid.uuid4()), count=1)

            self.result = self.service_response_builder.result(f"Changed to {reaction_type}d", 200)


        if initial_reaction and post_reaction.reaction_type == "like" and post.author != current_user:
            from apps.notification.tasks import create_notification_with_activity_task, notify_online_users_task

            event_id = f"post_reaction:{str(uuid.uuid4())}"

            create_notification_with_activity_task.delay(
                recipient_id=str(post.author.id), 
                actor_id=str(current_user.id), 
                notification_type="like", 
                post_id=str(post.id)
            ) #type:ignore

            notify_online_users_task.delay(
                actor_id=str(current_user.id), 
                message_type="like", 
                event_id=event_id, 
                target_user_id=str(post.author.id), 
                post_id=str(post.id)
            ) #type:ignore

        return self.result, self.error


    def remove_reaction(self, post_id, current_user):

        post = Post.objects.filter(id=post_id).first()

        if not post:
            return self.result, self.service_response_builder.not_found_error(message="Post not found")

        post_reaction = Reaction.objects.filter(post_id=post.id, user_id=current_user.id).first()

        if not post_reaction:
            self.error = self.service_response_builder.not_found_error("No reaction found")
            return self.result, self.error 

        post_reaction.delete()
        increment_metrics_task.delay(str(post.id), "post", post_reaction.reaction_type, str(uuid.uuid4()), count=-1)

        
        self.result = self.service_response_builder.result("Reaction removed")
        return self.result, self.error


    def get_reacted_post_ids(self, current_user, reaction_type=None):

        if reaction_type and reaction_type not in ("like", "dislike"):
            self.error = self.service_response_builder.bad_request_error("Invalid reaction type must be either (like) or (dislike)")
            return  self.result, self.error

        reactions = {
            "like":  [],
            "dislike":  [],
        }           

        if reaction_type:
            queryset = Reaction.objects.filter(
                user=current_user, reaction_type=reaction_type, post_id__isnull=False).order_by("-date_created").values_list("post_id", flat=True)
        else:
            queryset = Reaction.objects.filter(user=current_user, post_id__isnull=False).order_by("-date_created").values_list("post_id", "reaction_type")


        for reaction in queryset:
            if reaction_type:
                reactions[reaction_type].append(reaction.post_id)
            else:
                reactions[reaction[1]].append(reaction[0])

     
        self.result = self.service_response_builder.result(data=reactions)

        return self.result, self.error


class CommentReplyReactionService():
    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def toggle_reaction(self, comment_id, current_user, data):
        serializer = ToggleReactionSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        reaction_type = serializer.validated_data.get("reaction_type")
        
        comment = Comment.objects.filter(id=comment_id).first()

        if not comment:
            return self.result, self.service_response_builder.not_found_error(message="Not found")

        have_parent = True if comment.parent else False
        initial_reaction = False

        comment_reaction = Reaction.objects.filter(comment_id=comment.id, user_id=current_user.id).first()

        if comment_reaction is None:
            comment_reaction = Reaction.objects.create(reaction_type=reaction_type, comment_id=comment.id, user_id=current_user.id)

            increment_metrics_task.delay(str(comment.id), "comment", reaction_type, str(uuid.uuid4()), count=1)

            self.result = self.service_response_builder.result(f"{"Comment" if not have_parent else "Reply"} {reaction_type}d", status_code=201)
            initial_reaction = True

        else:
            if comment_reaction.reaction_type == reaction_type:
                self.error = self.service_response_builder.conflict_error(f"{"Comment" if not have_parent else "Reply"} already {reaction_type}d")
                return self.result, self.error
            
            comment_reaction.reaction_type = reaction_type
            comment_reaction.save(update_fields=["reaction_type"])

            if reaction_type == "like":
                increment_metrics_task.delay(str(comment.id), "comment", "like", str(uuid.uuid4()), count=1)
                increment_metrics_task.delay(str(comment.id), "comment", "dislike", str(uuid.uuid4()), count=-1)

            else:
                increment_metrics_task.delay(str(comment.id), "comment", "like", str(uuid.uuid4()), count=-1)
                increment_metrics_task.delay(str(comment.id), "comment", "dislike", str(uuid.uuid4()), count=1)
            
            self.result = self.service_response_builder.result(f"Changed to {reaction_type}d", 200)

        if initial_reaction and comment_reaction.reaction_type == "like" and comment.author != current_user:
            from apps.notification.tasks import create_notification_with_activity_task, notify_online_users_task

            event_id = f"comment_reaction:{str(uuid.uuid4())}"
            if not have_parent:
                create_notification_with_activity_task.delay(str(comment.author.id), str(current_user.id), "like", comment_id=str(comment.id))
                notify_online_users_task.delay(str(current_user.id), "like", event_id, target_user_id=str(comment.author.id), comment_id=str(comment.id))
            else:
                create_notification_with_activity_task.delay(str(comment.author.id), str(current_user.id), "like", reply_id=str(comment.id))
                notify_online_users_task.delay(str(current_user.id), "like", event_id, target_user_id=str(comment.author.id), reply_id=str(comment.id))
                            
        return self.result, self.error


    def remove_reaction(self, comment_id, current_user):

        comment = Comment.objects.filter(id=comment_id).first()

        if not comment:
            return self.result, self.service_response_builder.not_found_error(message="Post not found")

        comment_reaction = Reaction.objects.filter(comment_id=comment.id, user_id=current_user.id).first()

        if not comment_reaction:
            self.error = self.service_response_builder.not_found_error("No reaction found")
            return self.result, self.error 

        comment_reaction.delete()
        increment_metrics_task.delay(str(comment.id), "comment", comment_reaction.reaction_type, str(uuid.uuid4()), count=-1)

        
        self.result = self.service_response_builder.result("Reaction removed")
        return self.result, self.error


    def get_reacted_comment_ids(self, current_user, reaction_type=None):
        if reaction_type and reaction_type not in ("like", "dislike"):
            self.error = self.service_response_builder.bad_request_error("Invalid reaction type must be either (like) or (dislike)")
            return  self.result, self.error

        reactions = {
            "like":  [],
            "dislike":  [],
        }            

        if reaction_type:
            queryset = Reaction.objects.filter(
                user=current_user, reaction_type=reaction_type, comment_id__isnull=False).order_by("-date_created").values_list("comment_id", flat=True)
        else:
            queryset = Reaction.objects.filter(user=current_user, comment_id__isnull=False).order_by("-date_created").values_list("comment_id", "reaction_type")


        for reaction in queryset:
            if reaction_type:
                reactions[reaction_type].append(reaction.comment_id)
            else:
                reactions[reaction[1]].append(reaction[0])   

        self.result = self.service_response_builder.result(data=reactions)

        return self.result, self.error