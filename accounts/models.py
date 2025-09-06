from django.db import models
from django.contrib.auth.models import AbstractUser
from PIL import Image
import os
from django.conf import settings

# Create your models here.

class CustomUser(AbstractUser):
    is_employer = models.BooleanField(default=False)
    is_seeker = models.BooleanField(default=False)

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        if not self.pk and not hasattr(self, "_skip_inactive"):  # only for normal registration
            self.is_active = False
        super().save(*args, **kwargs)


def profile_upload_path(instance, filename):
    return f"profiles/{instance.user.id}/{filename}"

def resume_upload_path(instance, filename):
    return f"resumes/{instance.user.id}/{filename}"


def create_thumbnail(image_field, user_id):
    if not image_field:
        return None

    thumbnail_size = (200, 200)
    img = Image.open(image_field)

    if img.mode in ("RGBA", "P"):
        background = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "RGBA":
            background.paste(img, mask=img.split()[3])  # alpha channel
        else:
            background.paste(img)
        img = background
    else:
        img = img.convert("RGB")

    img.thumbnail(thumbnail_size)

    thumb_dir = os.path.join(settings.MEDIA_ROOT, "thumbnails", str(user_id))
    os.makedirs(thumb_dir, exist_ok=True)

    thumb_path = os.path.join(thumb_dir, "thumb.jpg")
    img.save(thumb_path, "JPEG", quality=85)

    return f"thumbnails/{user_id}/thumb.jpg"


class UserProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="profile")
    first_name = models.CharField(max_length=100,blank=True)
    last_name = models.CharField(max_length=100,blank=True)
    image = models.ImageField(upload_to=profile_upload_path, blank=True, null=True)
    resume = models.FileField(upload_to=resume_upload_path, blank=True, null=True)
    bio = models.TextField(blank=True)
    thumbnail = models.ImageField(upload_to="thumbnails/", blank=True, null=True)
    # Contact info
    phone = models.CharField(max_length=20, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)

    # Professional info
    years_experience = models.PositiveIntegerField(default=0)
    projects_count = models.PositiveIntegerField(default=0)

    # Extra
    languages = models.CharField(max_length=255, blank=True,
                                 null=True)  # comma-separated (e.g. "English, Spanish, Farsi")

    # Socials
    linkedin = models.URLField(blank=True, null=True)
    dribbble = models.URLField(blank=True, null=True)
    behance = models.URLField(blank=True, null=True)
    twitter = models.URLField(blank=True, null=True)

    # Skills (optional — could be ManyToMany later)
    skills = models.TextField(blank=True, help_text="Comma-separated skills, e.g. 'UI/UX, Figma, HTML/CSS'")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.image:
            relative_thumb_path = create_thumbnail(self.image.path, self.user.id)
            if relative_thumb_path and self.thumbnail.name != relative_thumb_path:
                self.thumbnail.name = relative_thumb_path
                super().save(update_fields=["thumbnail"])

    def __str__(self):
        return self.user.username