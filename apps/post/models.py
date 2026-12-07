import uuid

from django.db import models
from django.utils import timezone 
from core.model.base_model import BaseModel
from django.utils.text import slugify
from django.conf import settings



class PostTag(BaseModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)


    @classmethod
    def generate_unique_slug(cls, name, reserved_slugs=None):
        reserved_slugs = reserved_slugs or set()

        # Fallback if name is only symbols like "!!!"
        base_slug = slugify(name) or f"tag-{uuid.uuid4().hex[:6]}"
        slug = base_slug
        counter = 1

        while (
            slug in reserved_slugs
            or cls.objects.filter(slug=slug).exists()
        ):
            slug = f"{base_slug}-{counter}"
            counter += 1

        return slug

    def save(self, *args, **kwargs):
        self.name = self.name.strip().lower()
        if not self.slug:
            self.slug = self.generate_unique_slug(self.name)
        super().save(*args, **kwargs)



class Post(BaseModel):
    idempotency_key = models.CharField(max_length=36, null=True, blank=True)
    title = models.TextField(max_length=200, blank=True, null=True)
    content = models.TextField(max_length=3000, blank=True, null=True)
    date_created = models.DateTimeField(default=timezone.now, editable=False)
    date_edited = models.DateTimeField(null=True, blank=True)
    is_edited = models.BooleanField(default=False)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    tags = models.ManyToManyField("PostTag", related_name="posts", blank=True)
    batch_id = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["idempotency_key", "author"],
                name="post_unique_idempotency_key_for_author",
            ),
        ]


class PostMedia(BaseModel):
    public_id = models.CharField(max_length=100)
    secure_url = models.URLField(max_length=300)
    format = models.CharField(max_length=10)
    resource_type = models.CharField(max_length=20, choices=[("image", "Image"), ("video", "Video")])
    size = models.IntegerField()
    asset_folder = models.CharField(max_length=200)
    post = models.ForeignKey("Post", on_delete=models.CASCADE, related_name="medias")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="uploaded_medias")
    upload_session_id = models.CharField(max_length=50, null=True, blank=True)