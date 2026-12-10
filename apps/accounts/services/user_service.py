"""Creating and finding users. Raises LookupError when something is not found, PermissionError when the caller may
not do it and ValidationError when the input is not acceptable; the views turn those into responses."""
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from apps.accounts.profiles import PROFILE_RELATIONS
from apps.accounts.services.profile_service import PHONE_PATTERN, ProfileService, check_picture

User = get_user_model()


class UserService:

    @classmethod
    @transaction.atomic
    def create(cls, *, username, email, password, role_code, phone_number, first_name="", last_name="",
               profile_pic=None, general: dict = None, actor=None):
        """A new user with one role, and that role's profile filled with general (and profile_pic). Without an actor
        (self-registration) only a role that allows it (PARENT); an actor needs user.create and may only give a
        role whose permissions they hold."""
        from apps.core_auth.services.permission_service import has_permission
        from apps.core_auth.services.role_service import RoleService

        username = (username or "").strip()
        email = (email or "").strip().lower()
        phone_number = (phone_number or "").strip().replace(" ", "")

        if not username:
            raise ValidationError("username is required.")
        try:
            role = RoleService.get_role(role_code)
        except LookupError:
            raise ValidationError("Unknown role.")
        if actor is None or not has_permission(actor, "user.create"):
            if not role.allow_self_registration:
                raise PermissionError(f"Accounts with the {role.name} role are created by the school.")
            actor = None
        else:
            RoleService.check_can_grant(actor, role)
        validate_email(email)
        if not PHONE_PATTERN.match(phone_number):
            raise ValidationError("phone_number must be 9 to 15 digits, optionally starting with +.")
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("That username is already taken.")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with that email already exists.")
        if profile_pic is not None:
            check_picture(profile_pic)

        user = User(
            username=username, email=email, phone_number=phone_number,
            first_name=(first_name or "").strip(), last_name=(last_name or "").strip(),
        )
        validate_password(password, user)
        user.set_password(password)
        user.save()
        RoleService.assign(user=user, role=role, actor=actor)  # the signal creates the role's profile

        general = {k: v for k, v in (general or {}).items() if v is not None}
        if profile_pic is not None:
            general["profile_pic"] = profile_pic
        if general:
            ProfileService.update(user, general=general, actor=actor)
        return user

    @staticmethod
    def get(unique_id) -> User:
        user = (
            User.objects.select_related(*PROFILE_RELATIONS).prefetch_related("user_roles__role")
            .filter(unique_id=int(unique_id)).first()
            if str(unique_id).isdigit() else None
        )
        if user is None:
            raise LookupError("User not found.")
        return user
