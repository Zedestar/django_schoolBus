"""Creating and updating profiles. Raises ValidationError when the input is not acceptable and LookupError when the
user has no profile of that type."""
import re

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from PIL import Image

from apps.accounts.profiles import get_profiles, profile_model_for_role
from apps.dto.enums import DrivingLicenseClass, Gender

PHONE_PATTERN = re.compile(r"^\+?\d{9,15}$")
MAX_PICTURE_BYTES = 2 * 1024 * 1024
PICTURE_FORMATS = {"JPEG", "PNG", "WEBP"}


def check_picture(picture):
    """A real JPEG, PNG or WEBP image of at most 2 MB, whatever the file claims to be."""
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


def _clean_general(values: dict) -> dict:
    """The general fields given (None means "leave as it is"), checked and normalised."""
    cleaned = {}
    for field, value in values.items():
        if value is None:
            continue
        if field == "gender":
            if value and value not in Gender.values():
                raise ValidationError("gender must be MALE or FEMALE.")
        elif field == "date_of_birth":
            if value > timezone.localdate():
                raise ValidationError("date_of_birth cannot be in the future.")
        elif field == "national_id":
            value = re.sub(r"[\s-]", "", value)
            if value and not re.fullmatch(r"\d{20}", value):
                raise ValidationError("The NIDA number must be 20 digits.")
        elif field == "alternative_phone":
            value = value.strip().replace(" ", "")
            if value and not PHONE_PATTERN.match(value):
                raise ValidationError("alternative_phone must be 9 to 15 digits, optionally starting with +.")
        elif field == "profile_pic":
            check_picture(value)
        elif isinstance(value, str):
            value = value.strip()
        cleaned[field] = value
    return cleaned


def _clean_type_fields(model, values: dict, instance=None) -> dict:
    cleaned = {}
    for field, value in values.items():
        if value is None or field not in model.TYPE_FIELDS:
            continue
        if isinstance(value, str):
            value = value.strip()
        if field == "license_class" and value and value not in DrivingLicenseClass.values():
            raise ValidationError("license_class must be one of: " + ", ".join(DrivingLicenseClass.values()) + ".")
        if field == "license_number":
            value = value.upper() or None
            if value and model.objects.filter(license_number=value).exclude(pk=getattr(instance, "pk", None)).exists():
                raise ValidationError("Another driver has that licence number.")
        cleaned[field] = value
    return cleaned


class ProfileService:

    @staticmethod
    def ensure_for_role(user, role_code: str, actor=None):
        """Gives the user the profile of the role's type (back, if it was made inactive). A new profile copies the
        general information of the user's other profiles. Returns the profile, or None for a role without one."""
        model = profile_model_for_role(role_code)
        if model is None:
            return None
        profile = model.objects.filter(user=user).first()
        if profile is not None:
            if not profile.is_active:
                profile.is_active = True
                profile.updated_by = actor
                profile.save(update_fields=["is_active", "updated_by", "updated_at"])
            return profile
        others = get_profiles(user, active_only=False)
        general = {f: getattr(others[0], f) for f in model.GENERAL_FIELDS} if others else {}
        return model.objects.create(user=user, created_by=actor, **general)

    @staticmethod
    def deactivate_for_role(user, role_code: str, actor=None):
        model = profile_model_for_role(role_code)
        if model is None:
            return
        profile = model.objects.filter(user=user, is_active=True).first()
        if profile is not None:
            profile.is_active = False
            profile.updated_by = actor
            profile.save(update_fields=["is_active", "updated_by", "updated_at"])

    @staticmethod
    @transaction.atomic
    def update(user, *, general: dict = None, by_type: dict = None, actor=None) -> list:
        """Updates the user's profiles. general: the general fields, set on every active profile so they stay the
        same. by_type: {"DRIVER": {...}, ...}, the type's own fields. Returns the user's active profiles."""
        profiles = get_profiles(user)
        if not profiles:
            raise LookupError("This user has no profile yet: give them a role first.")
        general = _clean_general(general or {})
        by_type = by_type or {}
        unknown = set(by_type) - {p.PROFILE_TYPE for p in profiles}
        if unknown:
            raise ValidationError(f"This user has no {', '.join(sorted(unknown)).lower()} profile.")

        for profile in profiles:
            changes = {**general, **_clean_type_fields(type(profile), by_type.get(profile.PROFILE_TYPE, {}), profile)}
            if not changes:
                continue
            for field, value in changes.items():
                setattr(profile, field, value)
            profile.updated_by = actor
            profile.full_clean(exclude=["user", "created_by", "updated_by"])
            profile.save()
        return profiles
