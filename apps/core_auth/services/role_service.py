"""Giving users roles and taking them away. Raises LookupError when something is not found, PermissionError when
the actor may not do it and ValidationError when the request makes no sense."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction

from .permission_service import user_permissions

User = get_user_model()


class RoleService:

    @staticmethod
    def get_role(code):
        from apps.core_auth.models import Role

        role = Role.objects.filter(code=(code or "").strip().upper(), is_active=True).first()
        if role is None:
            raise LookupError("Role not found.")
        return role

    @staticmethod
    def check_can_grant(actor, role):
        """No privilege escalation: an actor may only give or take a role whose permissions they all hold
        themselves. Superusers may give any role."""
        if actor is None or actor.is_superuser:
            return
        role_codes = set(role.role_permissions.filter(is_active=True, permission__is_active=True)
                         .values_list("permission__code", flat=True))
        missing = role_codes - user_permissions(actor)
        if missing:
            raise PermissionError(f"You cannot give or take the {role.name} role: it has permissions you do not have.")

    @classmethod
    @transaction.atomic
    def assign(cls, *, user, role, actor=None):
        """Gives the user the role (again, if it was taken away). Returns the UserRole."""
        from apps.core_auth.models import UserRole

        if actor is not None and actor.pk == user.pk and not actor.is_superuser:
            raise PermissionError("You cannot change your own roles.")
        cls.check_can_grant(actor, role)
        user_role, created = UserRole.objects.get_or_create(
            user=user, role=role, defaults={"created_by": actor},
        )
        if not created and not user_role.is_active:
            user_role.is_active = True
            user_role.updated_by = actor
            user_role.save(update_fields=["is_active", "updated_by", "updated_at"])
        return user_role

    @classmethod
    @transaction.atomic
    def remove(cls, *, user, role, actor=None):
        from apps.core_auth.models import UserRole

        if actor is not None and actor.pk == user.pk and not actor.is_superuser:
            raise PermissionError("You cannot change your own roles.")
        cls.check_can_grant(actor, role)
        user_role = UserRole.objects.select_for_update().filter(user=user, role=role, is_active=True).first()
        if user_role is None:
            raise ValidationError(f"{user.username} does not have the {role.name} role.")
        user_role.is_active = False
        user_role.updated_by = actor
        user_role.save(update_fields=["is_active", "updated_by", "updated_at"])
        return user_role
