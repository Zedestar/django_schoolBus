"""Every failed login, from the API or the admin, goes through authenticate(), which sends user_login_failed.
Admin logins also send user_logged_in; the API records its successful logins itself (AuthService.login)."""
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from apps.core_auth.services.login_guard import LoginGuard


@receiver(user_login_failed)
def on_login_failed(sender, credentials, request=None, **kwargs):
    LoginGuard.record_failure(credentials.get("username", ""), request)


@receiver(user_logged_in)
def on_logged_in(sender, request, user, **kwargs):
    LoginGuard.record_success(user, request)


#  Permission cache ─────────────────────────────────────────────────────────
# A user's permissions are cached (permission_service); any change to who holds what clears the affected users.

from django.db.models.signals import post_delete, post_save  # noqa: E402

from apps.core_auth.services.permission_service import invalidate_role, invalidate_users  # noqa: E402


@receiver([post_save, post_delete], sender="core_auth.UserRole")
def on_user_role_changed(sender, instance, **kwargs):
    invalidate_users([instance.user_id])


@receiver([post_save, post_delete], sender="core_auth.RolePermission")
def on_role_permission_changed(sender, instance, **kwargs):
    invalidate_role(instance.role_id)


@receiver(post_save, sender="core_auth.Role")
def on_role_changed(sender, instance, **kwargs):
    invalidate_role(instance.pk)


@receiver(post_save, sender="core_auth.Permission")
def on_permission_changed(sender, instance, **kwargs):
    from apps.core_auth.models import RolePermission

    for role_id in set(RolePermission.objects.filter(permission=instance).values_list("role_id", flat=True)):
        invalidate_role(role_id)
