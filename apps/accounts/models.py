from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.common.utils.generators import generate_64bit_int_uuid
from apps.dto.enums import UserRole


class User(AbstractUser):
    """A person who signs in: a parent, the teacher in charge or a driver."""

    unique_id = models.BigIntegerField(default=generate_64bit_int_uuid, editable=False, unique=True, db_index=True)
    role = models.CharField(max_length=20, choices=UserRole.choices())
    phone_number = models.CharField(max_length=15)
    profile_pic = models.ImageField(upload_to="profile_pics", null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_user"
        verbose_name_plural = "USERS"

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
