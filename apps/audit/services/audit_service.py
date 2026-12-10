from contextlib import contextmanager

from apps.common.utils.thread_locals import (
    clear_current_context, get_current_ip, get_current_user, set_current_context,
)


def _object_id(instance) -> str:
    unique_id = getattr(instance, "unique_id", None)
    return str(unique_id if unique_id is not None else instance.pk)


class AuditService:

    @staticmethod
    def record(instance, action, changes: dict, user=None):
        """Writes one audit entry for instance. The signals call it for every save and delete; call it yourself
        only for changes they cannot see (QuerySet.update, bulk_create). user defaults to the acting user."""
        from apps.audit.models import AuditLog

        user = user if user is not None else get_current_user()
        if user is not None and not getattr(user, "is_authenticated", False):
            user = None
        ip = get_current_ip() or None
        # Nobody signed in: "anonymous" during a request (e.g. self-registration), "system" for commands and scripts.
        username = user.get_username() if user else ("anonymous" if ip else "")
        return AuditLog.objects.create(
            action=getattr(action, "value", action),
            app_label=instance._meta.app_label,
            model_name=instance._meta.model_name,
            object_id=_object_id(instance),
            object_repr=str(instance)[:250],
            changes=changes,
            performed_by=user,
            performed_by_username=username,
            ip_address=ip,
        )


@contextmanager
def audit_as(user=None, ip: str = ""):
    """Records changes made inside the block as done by user, for management commands and scripts:

        with audit_as(admin_user):
            student.save()
    """
    previous = (get_current_user(), get_current_ip())
    set_current_context(user=user, ip=ip)
    try:
        yield
    finally:
        if any(previous):
            set_current_context(user=previous[0], ip=previous[1])
        else:
            clear_current_context()
