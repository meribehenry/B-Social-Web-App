from datetime import datetime, timedelta, timezone
from django.db import IntegrityError, transaction
from rest_framework import status
from apps.analytics.models import PostAnalytics
from apps.upload.models import UploadBatch
from apps.upload.service import UploadService
from core.response import ServiceResponseBuilder
from .serializer import CreatePostSerializer, EditPostSerializer, PostSerializer, SearchResultSerializer
from .models import Post, PostMedia, PostTag
from apps.upload.service import UploadService
from apps.upload.tasks import delete_media_file_task
from core.logger.logger_client import get_logger
from .filter import PostFilter
from apps.post.pagination import PostCursorPagination
from .filter import PostFilter
from django.db.models import Q, Count, Prefetch
from core.pagination import build_pagination_dict
from django.contrib.auth import get_user_model
from apps.user.service import ProfileService
import uuid


logger = get_logger(__name__)


class PostService():

    def __init__(self):
        self.service_response_builder = ServiceResponseBuilder()
        self.error = {}
        self.result = {}


    def create_post_medias(self, medias, batch, post, current_user):
        logger.info("Creating post media/medias....")
        upload_session_to_update = []
        post_medias = []
        
        for upload_session in medias:

            post_medias.append(
                PostMedia(
                    secure_url=upload_session.secure_url,
                    size=upload_session.bytes,
                    format=upload_session.format,
                    asset_folder=upload_session.asset_folder,
                    resource_type=upload_session.resource_type,
                    public_id=upload_session.public_id,
                    upload_session_id=upload_session.id, 
                    post=post, 
                    user=current_user
                )
            )

            upload_session.status = "USED"
            upload_session.updated_at = datetime.now(timezone.utc)
            upload_session_to_update.append(upload_session)

        PostMedia.objects.bulk_create(post_medias)
        UploadService().get_upload_session_model().objects.bulk_update(upload_session_to_update, ["status", "updated_at"])

        batch.status = "USED"
        batch.updated_at = datetime.now(timezone.utc)
        batch.save(update_fields=["status", "updated_at"])
        logger.info("Post media/medias successfully created")

    def create_and_set_tag(self, tags, post):

        names = []            
        for tag in tags:
            name = tag.strip()
            names.append(name)

        if not names: return

        existing_names = set(
            PostTag.objects.filter(name__in=names).values_list("name", flat=True)
        )

        tag_objects = []
        reserved_slugs = set()

        for name in names:
            if name not in existing_names:
                slug = PostTag.generate_unique_slug(name, reserved_slugs)
                reserved_slugs.add(slug)
                tag_objects.append(PostTag(name=name, slug=slug))

        if tag_objects:
            PostTag.objects.bulk_create(tag_objects, ignore_conflicts=True)

        post.tags.set(PostTag.objects.filter(name__in=names))


    def post_not_found_result(self):
        self.error = self.service_response_builder.not_found_error(
            message="Post not found"
        )
        logger.info("Post not found")
        return self.result, self.error


    def create_post(self, data, current_user):
        logger.info("Post creation starting....")

        serializer = CreatePostSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        title = validated_data.get("title", "")
        content = validated_data.get("content", "")
        batch_id = validated_data.get("batch_id")
        idempotency_key = validated_data.get("idempotency_key")
        tags = validated_data.get("tags")

        if not content and not batch_id:
            self.error = self.service_response_builder.bad_request_error(
                message="Invaild request. Post must contain either a content or media files (batch_id)"
            )
            logger.info("Post creation faied (Invalid request). Post must contain either a content or media files (batch_id)")
            return self.result, self.error 

        medias = []
        batch = ""

        if batch_id:
            validate_result = UploadService().validate_upload(batch_id, "post")
            if isinstance(validate_result, tuple):
                return validate_result

            medias, batch = validate_result["medias"], validate_result["batch"] 

        try:

            with transaction.atomic():
                post = Post.objects.create(
                    idempotency_key=idempotency_key,
                    title=title,
                    content=content,
                    author=current_user,
                    )
                
                
                if tags:
                    logger.info("Creating post tag/tags....")
                    self.create_and_set_tag(tags, post)
                    logger.info("Post tag/tags created")

                if batch_id:
                    post.batch_id=batch.id
                    post.save(update_fields=["batch_id"])

                if medias:
                    self.create_post_medias(medias, batch, post, current_user)


                PostAnalytics.objects.create(post=post, user=current_user)

                optimised_post = Post.objects.select_related(
                    "author",
                    "analytics"
                    ).prefetch_related(
                        "medias", 
                        ).get(
                            pk=post.id
                            )

            self.result = self.service_response_builder.result(
                message = "Post successfully created",
                status_code = status.HTTP_201_CREATED,
                data = {"post": PostSerializer(optimised_post).data}
            )

            ProfileService().increment_count(current_user.id, "post", count=1)
            
            from apps.notification.tasks import create_activity_task, notify_online_users_task

            event_id = f"post:{str(uuid.uuid4())}"

            create_activity_task.delay(str(current_user.id), activity_type="post", post_id=str(optimised_post.id))
            notify_online_users_task.delay(str(current_user.id), "post", event_id, post_id=str(optimised_post.id))

            logger.info("Post successfully created")
            return self.result, self.error


        except IntegrityError as exc:
            post = Post.objects.select_related(
                    "author",
                    "analytics"
                    ).prefetch_related(
                        "medias", 
                        ).filter(idempotency_key=idempotency_key, author=current_user).first()
            if not post:
                raise exc
            
            self.result = self.service_response_builder.result(
                message = "Post already created",
                status_code = status.HTTP_200_OK,
                data = {"post": PostSerializer(post).data}
            )    

        except Exception as exc:
            self.error = self.service_response_builder.internal_server_error(
            message="Could not create post. Please try again"
            )
            logger.info("Could not create post")
        
        return self.result, self.error



    def edit_post(self, post_id, data, current_user):
        logger.info("Updating post....")
        post = Post.objects.select_related("author", "analytics").prefetch_related("medias").filter(id=post_id).first()
    
        if not post:
            return self.post_not_found_result()

        if post.author != current_user:
            self.error = self.service_response_builder.forbidden_error(
                message= "You are not authorized to perform this action"
            )
            logger.info("User not authorized")
            return self.result, self.error
        

        if datetime.now(timezone.utc) > (post.date_created + timedelta(hours=48)):
            self.error =  self.service_response_builder.validation_error(
                message="Post cannot be edited after 48 hours"
            )
            logger.info("Cannot edit post after 48 hours")
            return self.result, self.error
        
        serializer = EditPostSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        title=  validated_data.get("title", "")
        content =  validated_data.get("content", "")
        batch_id =  validated_data.get("batch_id", "")
        tags =  validated_data.get("tags", [])

        if content is None and batch_id is None and tags is None and title is None:
            self.error = self.service_response_builder.bad_request_error(
                message="Invaild request. Please ensure you update at least one field"
            )
            logger.info("Invaild request. No field updated, all is None")
            return self.result, self.error 

        if (not post.title and not title) and (not post.content and not content) and (not post.medias.all() and not batch_id)\
            and not (post.tags.all() and not tags):
            self.error = self.service_response_builder.bad_request_error(
                message="Invaild request. Please ensure you update at least one field"
            )
            logger.info("Invaild request. No field updated")
            return self.result, self.error 
        
        medias = []
        batch = ""

        try:
            if batch_id:
                validate_result = UploadService().validate_upload(batch_id, "post")
                if isinstance(validate_result, tuple):
                    return validate_result

                medias, batch = validate_result["medias"], validate_result["batch"] 
            
            with transaction.atomic():
                post_updated_fields = []
                if title is not None: 
                    post.title = title
                    post_updated_fields.append("title")
                    logger.info("Title updated")

                if content is not None: 
                    post.content = content
                    post_updated_fields.append("content")
                    logger.info("Content updated")

                if tags is not None:
                    post.tags.all().delete()
                    self.create_and_set_tag(tags, post)
                    logger.info("Tags updated")

                old_post_medias = []

                if batch_id is not None:
                    old_batch = UploadBatch.objects.prefetch_related("uploads").filter(id=post.batch_id).first()
                    
                    if old_batch:
                        old_batch.uploads.all().update(status="UNUSED")
                        old_batch.status = "UNUSED"
                        old_batch.save(update_fields=["status"])
                        logger.info("Marked old media file upload as unused")

                    if batch_id == "" and post.medias.exists():
                        post.batch_id = None
                        post_updated_fields.append("batch_id")
                        logger.info("Changed the post batch_id to none")

                    if batch_id:
                        post.batch_id = batch.id
                        post_updated_fields.append("batch_id")
                        logger.info("Changed the post batch_id to to the new batch_id")

                    query_dict = post.medias.all().values_list("public_id", "resource_type")
                    
                    for public_id, resource_type in query_dict:
                        old_post_medias.append( 
                            {
                                "public_id": public_id, 
                                "resource_type": resource_type
                            }
                        )

                    post.medias.all().delete()
                    logger.info("Deleted all the old post media if they existed")

                    if medias:
                        self.create_post_medias(medias, batch, post, current_user)

                post.is_edited = True
                post.date_edited = datetime.now(timezone.utc)
                post.save(update_fields=[*post_updated_fields,"is_edited", "date_edited"])

                self.result = self.service_response_builder.result(
                    message = "Post successfully updated",
                    status_code = status.HTTP_200_OK,
                    data = {"post": PostSerializer(post).data}
                )

                if old_post_medias:
                    # Send old files to celery worker to be deleted in cloudinary
                    sorted_old_post_medias = UploadService().sort_old_media_files(old_post_medias)
                    delete_media_file_task.delay(public_ids=sorted_old_post_medias["image"], resource_type="image") # type: ignore
                    delete_media_file_task.delay(public_ids=sorted_old_post_medias["video"], resource_type="video") # type: ignore

                logger.info("Post successfully updated")

        except Exception:

            self.error = self.service_response_builder.internal_server_error(
                message="Could not edit post. Please try again"
            )
            logger.info("Could not edit post")
        
        return self.result, self.error


    def delete_post(self, post_id, current_user):
        logger.info("Deleting post....")
        post = Post.objects.select_related("author").prefetch_related("medias", "tags").filter(id=post_id).first()

        if not post:
            return self.post_not_found_result()

        if post.author != current_user:
            self.error = self.service_response_builder.forbidden_error(
                message= "You are not authorized to perform this action"
            )
            logger.info("User not authorized")
            return self.result, self.error

        old_post_medias = []

        try:
            with transaction.atomic():
                if post.medias.all(): # type: ignore
                    old_post_medias = post.medias.all().values("public_id", "resource_type") # type: ignore
                    post.medias.all().delete() # type: ignore
                    logger.info("Deleted all the post media")

                post.delete()
                
            ProfileService().increment_count(current_user.id, "post", count=-1)

        except Exception as exc:
            return self.result, self.service_response_builder.internal_server_error()

        self.result = self.service_response_builder.result(
            message = "Post successfully deleted",
            status_code = status.HTTP_200_OK,
        )
        
        # Delete it files from storage
        if old_post_medias:
            sorted_old_post_medias = UploadService().sort_old_media_files(old_post_medias)
            delete_media_file_task.delay(public_ids=sorted_old_post_medias["image"], resource_type="image") # type: ignore
            delete_media_file_task.delay(public_ids=sorted_old_post_medias["video"], resource_type="video") # type: ignore

        logger.info("Post deleted successfully")
        return self.result, self.error


    def view_posts(self, request, current_view_instance):
        search_term = request.GET.get("search")


        if search_term:
            User = get_user_model()
            
            queryset = User.objects.filter(
                Q(username__icontains=search_term) |
                Q(profile__display_name__icontains=search_term) |
                Q(posts__title__icontains=search_term) |
                Q(posts__content__icontains=search_term) |
                Q(posts__tags__name__icontains=search_term)
            ).distinct().prefetch_related(
                Prefetch("posts", queryset=Post.objects.defer("batch_id").select_related("author", "analytics").prefetch_related("medias").order_by("-date_created"), to_attr="user_posts")
                ).select_related("profile")

        else:
            queryset = Post.objects.defer("batch_id").select_related("author", "analytics").prefetch_related("medias")

            # Apply django-filter
            filterset = PostFilter(request.GET, queryset=queryset, request=request)
            if not filterset.is_valid():
                self.error = {
                    "message": "Invalid filter", 
                    "error": filterset.errors,
                    "status_code": status.HTTP_400_BAD_REQUEST
                    }
                return self.result, self.error
            queryset = filterset.qs
        
        # NO OrderingFilter here! Cursor pagination handles it.

        # Differentiate different page for search and normal post retrival
        paginator = PostCursorPagination()

        if search_term:
            # Handles search pagination
            paginator.ordering = "username"
            paginator.ordering_fields = ["date_joined", "username"]
            paginator.page_size = 10
            paginator.max_page_size = 20

            # Apply Cursor Pagination (it calls get_ordering() internally)
            page = paginator.paginate_queryset(queryset, request, view=current_view_instance)

        else:
            paginator.ordering = "-engagement_score" if request.GET.get("trending") == "true" else paginator.ordering
            page = paginator.paginate_queryset(queryset, request, view=current_view_instance)


        serializer_class, key_name = (PostSerializer, "posts") if not search_term else (SearchResultSerializer, "users")

        if page is not None:
            serializer = serializer_class(page, many=True)
            self.result = self.service_response_builder.result(data={key_name:serializer.data}, 
                                                                    pagination=build_pagination_dict(paginator)
                                                                    )
            return self.result, self.error

        # Fallback
        serializer = serializer_class(queryset, many=True)

        self.result = self.service_response_builder.result(data={key_name:serializer.data})
        return self.result, self.error


    def get_post_model(self):
        return Post