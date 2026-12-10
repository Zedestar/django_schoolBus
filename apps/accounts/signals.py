"""A user's profiles follow their roles: however a role is given or taken (API, admin, seed), the matching profile
is created, made active again, or made inactive."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.services.profile_service import ProfileService
from apps.common.utils.thread_locals import get_current_user


@receiver(post_save, sender="core_auth.UserRole")
def sync_profile_with_role(sender, instance, raw=False, **kwargs):
    if raw:
        return
    actor = get_current_user()
    actor = actor if actor is not None and actor.is_authenticated else None
    if instance.is_active:
        ProfileService.ensure_for_role(instance.user, instance.role.code, actor=actor)
    else:
        ProfileService.deactivate_for_role(instance.user, instance.role.code, actor=actor)
