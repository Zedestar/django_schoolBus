from datetime import date

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from apps.common.models import BaseModel
from apps.common.utils.generators import generate_64bit_int_uuid
from apps.dto.enums import DrivingLicenseClass, Gender


class User(AbstractUser):
    """A person who signs in: a parent, a teacher, a driver or a school admin. What they may do comes from their
    roles (core_auth.UserRole); who they are, from their profiles (one per type, see BaseProfile)."""

    unique_id = models.BigIntegerField(default=generate_64bit_int_uuid, editable=False, unique=True, db_index=True)
    phone_number = models.CharField(max_length=15)
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_user"
        verbose_name_plural = "USERS"

    def __str__(self):
        return self.username

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        instance._loaded_contact = (instance.__dict__.get("email"), instance.__dict__.get("phone_number"))
        return instance

    def save(self, *args, **kwargs):
        # A changed email or phone number is not verified any more, however it was changed (API, admin, shell).
        loaded_email, loaded_phone = getattr(self, "_loaded_contact", (None, None))
        if not self._state.adding:
            update_fields = kwargs.get("update_fields")
            if loaded_email is not None and self.email != loaded_email:
                self.is_email_verified = False
                if update_fields is not None:
                    kwargs["update_fields"] = {*update_fields, "is_email_verified"}
            if loaded_phone is not None and self.phone_number != loaded_phone:
                self.is_phone_verified = False
                if update_fields is not None:
                    kwargs["update_fields"] = {*kwargs["update_fields"], "is_phone_verified"}
        super().save(*args, **kwargs)
        self._loaded_contact = (self.email, self.phone_number)


#  Profiles ─────────────────────────────────────────────────────────────────

nida_validator = RegexValidator(r"^\d{20}$", "NIDA number must be 20 digits.")


class BaseProfile(BaseModel):
    """The general information every type of user has. Abstract: each type has its own table with these fields
    plus its own. A profile is created when the user is given the matching role (accounts/profiles.py) and is made
    inactive, not deleted, when the role is taken away."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="%(class)s")
    middle_name = models.CharField(max_length=150, blank=True, default="")
    gender = models.CharField(max_length=10, choices=Gender.choices(), blank=True, default="")
    date_of_birth = models.DateField(null=True, blank=True)
    profile_pic = models.ImageField(upload_to="profile_pics", null=True, blank=True)
    national_id = models.CharField(
        "NIDA number", max_length=20, blank=True, default="", validators=[nida_validator],
        help_text="20 digits, without dashes.",
    )
    alternative_phone = models.CharField(max_length=15, blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")

    # The general fields: kept the same on every profile of one person (ProfileService.update_general).
    GENERAL_FIELDS = ("middle_name", "gender", "date_of_birth", "profile_pic", "national_id", "alternative_phone",
                      "address")
    # The fields each type adds; set by the subclasses.
    TYPE_FIELDS: tuple = ()
    PROFILE_TYPE = ""

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self.user} ({self.PROFILE_TYPE.replace('_', ' ').title()})"

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        born = self.date_of_birth
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


class ParentProfile(BaseProfile):
    occupation = models.CharField(max_length=150, blank=True, default="")
    workplace = models.CharField(max_length=150, blank=True, default="")

    TYPE_FIELDS = ("occupation", "workplace")
    PROFILE_TYPE = "PARENT"

    class Meta:
        db_table = "parent_profile"
        verbose_name_plural = "PARENT PROFILES"


class TeacherProfile(BaseProfile):
    employee_number = models.CharField(max_length=50, blank=True, default="")
    tsc_number = models.CharField("TSC number", max_length=50, blank=True, default="",
                                  help_text="Teachers Service Commission check number.")
    qualification = models.CharField(max_length=150, blank=True, default="")

    TYPE_FIELDS = ("employee_number", "tsc_number", "qualification")
    PROFILE_TYPE = "TEACHER"

    class Meta:
        db_table = "teacher_profile"
        verbose_name_plural = "TEACHER PROFILES"


class DriverProfile(BaseProfile):
    license_number = models.CharField(max_length=30, null=True, blank=True, unique=True)
    license_class = models.CharField(max_length=5, choices=DrivingLicenseClass.choices(), blank=True, default="")
    license_expiry_date = models.DateField(null=True, blank=True)
    years_of_experience = models.PositiveSmallIntegerField(null=True, blank=True)

    TYPE_FIELDS = ("license_number", "license_class", "license_expiry_date", "years_of_experience")
    PROFILE_TYPE = "DRIVER"

    class Meta:
        db_table = "driver_profile"
        verbose_name_plural = "DRIVER PROFILES"

    @property
    def is_license_valid(self) -> bool:
        """A licence on file that has not expired. Trips will refuse a driver without one."""
        return bool(self.license_number and self.license_expiry_date
                    and self.license_expiry_date >= timezone.localdate())


class SchoolAdminProfile(BaseProfile):
    employee_number = models.CharField(max_length=50, blank=True, default="")
    position = models.CharField(max_length=150, blank=True, default="")

    TYPE_FIELDS = ("employee_number", "position")
    PROFILE_TYPE = "SCHOOL_ADMIN"

    class Meta:
        db_table = "school_admin_profile"
        verbose_name_plural = "SCHOOL ADMIN PROFILES"
