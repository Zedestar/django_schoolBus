from django.conf import settings
from django.db import models

from apps.dto.enums import AuditAction


class AuditLog(models.Model):
    """One change to one row: who made it, from where, when, and each field's old and new value. Written by
    signals.py for every model, inside the same transaction as the change, so a rolled-back change leaves no
    entry. Never edited or deleted from the app."""

    action = models.CharField(max_length=10, choices=AuditAction.choices(), db_index=True)
    app_label = models.CharField(max_length=100, db_index=True)
    model_name = models.CharField(max_length=100, db_index=True)
    object_id = models.CharField(max_length=64, db_index=True, help_text="unique_id when the model has one.")
    object_repr = models.CharField(max_length=250)
    changes = models.JSONField(default=dict, help_text='{"field": {"old": ..., "new": ...}}')
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs",
    )
    performed_by_username = models.CharField(
        max_length=150, blank=True, help_text='Kept even if the user is deleted; "anonymous" for a request with no one signed in, empty for system.',
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "audit_log"
        ordering = ["-timestamp", "-id"]
        verbose_name_plural = "AUDIT LOGS"
        indexes = [models.Index(fields=["app_label", "model_name", "object_id"], name="audit_object_idx")]

    def __str__(self):
        return f"{self.action} {self.app_label}.{self.model_name}#{self.object_id} by {self.performer}"

    @property
    def performer(self) -> str:
        return self.performed_by_username or "system"
