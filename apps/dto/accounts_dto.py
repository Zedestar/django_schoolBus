from datetime import datetime
from typing import Optional

import strawberry

from .common.base import BaseFilteringInput, BaseObject
from .enums import UserRole

UserRoleEnum = strawberry.enum(UserRole, name="UserRole")


#  Outputs ───────────────────────────────────────────────────────────────────

@strawberry.type
class UserObject(BaseObject):
    username: str
    email: str
    first_name: str
    last_name: str
    full_name: str
    role: str
    phone_number: str
    profile_pic_url: Optional[str] = None
    date_joined: Optional[datetime] = None


#  Inputs ────────────────────────────────────────────────────────────────────

@strawberry.input
class CreateUserInput:
    username: str
    email: str
    password: str
    role: UserRoleEnum
    phone_number: str
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""


@strawberry.input
class UserFilteringInput(BaseFilteringInput):
    role: Optional[UserRoleEnum] = None
