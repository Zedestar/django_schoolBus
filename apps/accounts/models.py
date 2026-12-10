from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.common.utils.generators import generate_64bit_int_uuid


class User(AbstractUser):
    """A person who signs in: a parent, a teacher, a driver or a school admin. What they may do comes from their
    roles (core_auth.UserRole)."""

    unique_id = models.BigIntegerField(default=generate_64bit_int_uuid, editable=False, unique=True, db_index=True)
    phone_number = models.CharField(max_length=15)
    profile_pic = models.ImageField(upload_to="profile_pics", null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_user"
        verbose_name_plural = "USERS"

    def __str__(self):
        return self.username
