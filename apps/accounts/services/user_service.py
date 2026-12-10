"""Creating and finding users. Raises LookupError when something is not found and ValidationError when the input is
not acceptable; the views turn those into responses."""
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from PIL import Image

from apps.dto.enums import UserRole

User = get_user_model()

PHONE_PATTERN = re.compile(r"^\+?\d{9,15}$")
MAX_PICTURE_BYTES = 2 * 1024 * 1024
PICTURE_FORMATS = {"JPEG", "PNG", "WEBP"}


class UserService:

    @staticmethod
    def _check_picture(picture):
        if picture.size > MAX_PICTURE_BYTES:
            raise ValidationError("The profile picture must be 2 MB or smaller.")
        try:
            image = Image.open(picture)
            image.verify()
        except Exception:
            raise ValidationError("The profile picture is not a valid image.")
        finally:
            picture.seek(0)
        if image.format not in PICTURE_FORMATS:
            raise ValidationError("The profile picture must be a JPEG, PNG or WEBP image.")

    @classmethod
    @transaction.atomic
    def create(cls, *, username, email, password, role, phone_number, first_name="", last_name="", profile_pic=None):
        username = (username or "").strip()
        email = (email or "").strip().lower()
        phone_number = (phone_number or "").strip().replace(" ", "")

        if not username:
            raise ValidationError("username is required.")
        if role not in UserRole.values():
            raise ValidationError("role must be one of: " + ", ".join(UserRole.values()) + ".")
        validate_email(email)
        if not PHONE_PATTERN.match(phone_number):
            raise ValidationError("phone_number must be 9 to 15 digits, optionally starting with +.")
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("That username is already taken.")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with that email already exists.")
        if profile_pic is not None:
            cls._check_picture(profile_pic)

        user = User(
            username=username, email=email, role=role, phone_number=phone_number,
            first_name=(first_name or "").strip(), last_name=(last_name or "").strip(),
        )
        validate_password(password, user)
        user.set_password(password)
        if profile_pic is not None:
            user.profile_pic = profile_pic
        user.save()
        return user

    @staticmethod
    def get(unique_id) -> User:
        user = User.objects.filter(unique_id=int(unique_id)).first() if str(unique_id).isdigit() else None
        if user is None:
            raise LookupError("User not found.")
        return user
