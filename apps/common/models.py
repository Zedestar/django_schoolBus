from django.conf import settings
from django.db import models

from .utils.generators import generate_64bit_int_uuid


class BaseModel(models.Model):
    """Every model of the system extends this: a public unique_id (never expose the database id), when and by whom
    a row was made and changed, and is_active for soft deletes."""

    unique_id = models.BigIntegerField(default=generate_64bit_int_uuid, editable=False, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_updated",
    )

    class Meta:
        abstract = True
