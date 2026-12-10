"""What a user may do. A user's permissions are the active permissions of their active roles; they are cached per
user and the cache is cleared by signals.py whenever a role, its permissions or a user's roles change."""
from django.core.cache import cache

CACHE_TIMEOUT = 300


def _cache_key(user_id) -> str:
    return f"user_perms:{user_id}"


def user_permissions(user) -> set[str]:
    if not user or not user.is_authenticated:
        return set()
    perms = cache.get(_cache_key(user.pk))
    if perms is None:
        from apps.core_auth.models import Permission

        perms = set(
            Permission.objects.filter(
                is_active=True,
                role_permissions__is_active=True,
                role_permissions__role__is_active=True,
                role_permissions__role__user_roles__is_active=True,
                role_permissions__role__user_roles__user=user,
            ).values_list("code", flat=True)
        )
        cache.set(_cache_key(user.pk), perms, timeout=CACHE_TIMEOUT)
    return perms


def user_role_codes(user) -> list[str]:
    if not user or not user.is_authenticated:
        return []
    return list(
        user.user_roles.filter(is_active=True, role__is_active=True)
        .order_by("role__code").values_list("role__code", flat=True)
    )


def has_permission(user, code: str) -> bool:
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or code in user_permissions(user)


def invalidate_users(user_ids) -> None:
    for user_id in set(user_ids):
        cache.delete(_cache_key(user_id))


def invalidate_role(role_id) -> None:
    from apps.core_auth.models import UserRole

    invalidate_users(UserRole.objects.filter(role_id=role_id).values_list("user_id", flat=True))
