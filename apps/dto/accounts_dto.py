from datetime import date, datetime
from typing import List, Optional

import strawberry

from .common.base import BaseFilteringInput, BaseObject
from .enums import DrivingLicenseClass, Gender

GenderEnum = strawberry.enum(Gender, name="Gender")
DrivingLicenseClassEnum = strawberry.enum(DrivingLicenseClass, name="DrivingLicenseClass")


#  Outputs ───────────────────────────────────────────────────────────────────

@strawberry.type
class ParentDetailsObject:
    occupation: str
    workplace: str


@strawberry.type
class TeacherDetailsObject:
    employee_number: str
    tsc_number: str
    qualification: str


@strawberry.type
class DriverDetailsObject:
    license_number: Optional[str] = None
    license_class: str = ""
    license_expiry_date: Optional[date] = None
    years_of_experience: Optional[int] = None
    is_license_valid: bool = False


@strawberry.type
class SchoolAdminDetailsObject:
    employee_number: str
    position: str


@strawberry.type
class ProfileObject(BaseObject):
    """One profile: the general information, and the details of its type (only that type's field is set)."""
    profile_type: str
    email: str = strawberry.field(default="", description="The user's email (one per person).")
    is_email_verified: bool = False
    phone_number: str = strawberry.field(default="", description="The user's phone number (one per person).")
    is_phone_verified: bool = False
    middle_name: str = ""
    gender: str = ""
    date_of_birth: Optional[date] = None
    age: Optional[int] = None
    profile_pic_url: Optional[str] = None
    national_id: Optional[str] = strawberry.field(
        default=None, description="Shown to the user themself and to holders of user.update; null otherwise.",
    )
    alternative_phone: str = ""
    address: str = ""
    parent: Optional[ParentDetailsObject] = None
    teacher: Optional[TeacherDetailsObject] = None
    driver: Optional[DriverDetailsObject] = None
    school_admin: Optional[SchoolAdminDetailsObject] = None


@strawberry.type
class UserObject(BaseObject):
    username: str
    email: str
    first_name: str
    last_name: str
    full_name: str
    roles: List[str]
    phone_number: str
    is_email_verified: bool = False
    is_phone_verified: bool = False
    profile_pic_url: Optional[str] = strawberry.field(default=None, description="From the user's profiles.")
    date_joined: Optional[datetime] = None
    profiles: List[ProfileObject] = strawberry.field(default_factory=list)


#  Inputs ────────────────────────────────────────────────────────────────────

@strawberry.input
class GeneralProfileInput:
    """The general information. Left out (null) keeps a field as it is."""
    middle_name: Optional[str] = None
    gender: Optional[GenderEnum] = None
    date_of_birth: Optional[date] = None
    national_id: Optional[str] = strawberry.field(default=None, description="NIDA number, 20 digits.")
    alternative_phone: Optional[str] = None
    address: Optional[str] = None


@strawberry.input
class CreateUserInput:
    username: str
    email: str
    password: str
    phone_number: str
    role_code: str = strawberry.field(
        default="PARENT",
        description="Without being signed in only PARENT; holders of user.create may give any role they hold.",
    )
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""
    profile: Optional[GeneralProfileInput] = None


@strawberry.input
class ParentDetailsInput:
    occupation: Optional[str] = None
    workplace: Optional[str] = None


@strawberry.input
class TeacherDetailsInput:
    employee_number: Optional[str] = None
    tsc_number: Optional[str] = None
    qualification: Optional[str] = None


@strawberry.input
class DriverDetailsInput:
    license_number: Optional[str] = None
    license_class: Optional[DrivingLicenseClassEnum] = None
    license_expiry_date: Optional[date] = None
    years_of_experience: Optional[int] = None


@strawberry.input
class SchoolAdminDetailsInput:
    employee_number: Optional[str] = None
    position: Optional[str] = None


@strawberry.input
class UpdateProfileInput:
    """general goes to every profile of the user; each type's details only to that profile, if the user has it."""
    general: Optional[GeneralProfileInput] = None
    parent: Optional[ParentDetailsInput] = None
    teacher: Optional[TeacherDetailsInput] = None
    driver: Optional[DriverDetailsInput] = None
    school_admin: Optional[SchoolAdminDetailsInput] = None


@strawberry.input
class UserFilteringInput(BaseFilteringInput):
    role_code: Optional[str] = None
