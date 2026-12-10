"""Automatic audit of every model: no app has to do anything for its models to be audited.

  pre_save    reads the row as it is in the database (updates only)
  post_save   writes CREATE with the new values, or UPDATE with only the fields that changed
  post_delete writes DELETE with the values the row had

The acting user and IP come from apps.common.utils.thread_locals (set per request). Saves outside a request
(management commands, shell) are recorded as "system" unless run inside audit_as(user).

Not seen by signals: QuerySet.update() and bulk_create(). For audited models, save rows one by one or call
AuditService.record yourself."""
from django.db.models import FileField
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from apps.dto.enums import AuditAction

# Models never audited (label_lower).
AUDIT_EXCLUDE = {
    "audit.auditlog",               # the log itself
    "core_auth.userloginaudit",     # its own log of login attempts
    "core_auth.refreshtoken",       # one row per login and refresh: noise
    "core_auth.usersecuritystate",  # failed-login counter; the attempts are in userloginaudit
    "admin.logentry",
    "sessions.session",
    "contenttypes.contenttype",
    "migrations.migration",
}

# Fields left out of every diff.
FIELD_EXCLUDE = {"updated_at", "updated_by", "last_login"}

# Fields whose change is recorded, but never their value.
FIELD_MASK = {"password", "token_hash", "national_id"}


def is_audited(instance) -> bool:
    return instance._meta.label_lower not in AUDIT_EXCLUDE


def _fields(instance):
    return [f for f in instance._meta.concrete_fields if f.name not in FIELD_EXCLUDE]


def _value(instance, field):
    """A field's stored value, JSON-safe. Foreign keys as their id (no extra query), files as their name."""
    value = getattr(instance, field.attname)
    if value is None:
        return None
    if isinstance(field, FileField):
        return value.name or None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, (bool, int, float, str)):
        return value
    return str(value)


def _shown(field, value):
    return "(hidden)" if field.name in FIELD_MASK and value is not None else value


def _snapshot(instance) -> dict:
    return {f.name: _value(instance, f) for f in _fields(instance)}


@receiver(pre_save)
def remember_old_values(sender, instance, raw=False, **kwargs):
    instance._audit_old = None
    if raw or not is_audited(instance) or instance._state.adding or instance.pk is None:
        return
    old = sender._base_manager.filter(pk=instance.pk).first()
    instance._audit_old = _snapshot(old) if old is not None else None


@receiver(post_save)
def audit_save(sender, instance, created, raw=False, **kwargs):
    if raw or not is_audited(instance):
        return
    from apps.audit.services.audit_service import AuditService

    if created:
        changes = {f.name: {"old": None, "new": _shown(f, _value(instance, f))}
                   for f in _fields(instance) if _value(instance, f) not in (None, "")}
        AuditService.record(instance, AuditAction.CREATE, changes)
        return

    old = getattr(instance, "_audit_old", None) or {}
    changes = {}
    for field in _fields(instance):
        before, after = old.get(field.name), _value(instance, field)
        if before != after:
            changes[field.name] = {"old": _shown(field, before), "new": _shown(field, after)}
    if changes:  # a save that changed nothing is not worth a row
        AuditService.record(instance, AuditAction.UPDATE, changes)


@receiver(post_delete)
def audit_delete(sender, instance, **kwargs):
    if not is_audited(instance):
        return
    from apps.audit.services.audit_service import AuditService

    changes = {f.name: {"old": _shown(f, _value(instance, f)), "new": None}
               for f in _fields(instance) if _value(instance, f) not in (None, "")}
    AuditService.record(instance, AuditAction.DELETE, changes)
