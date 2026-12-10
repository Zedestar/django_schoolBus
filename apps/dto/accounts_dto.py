from datetime import datetime
from typing import List, Optional

import strawberry

from .common.base import BaseFilteringInput, BaseObject


#  Outputs ───────────────────────────────────────────────────────────────────

@strawberry.type
class UserObject(BaseObject):
    username: str
    email: str
    first_name: str
    last_name: str
    full_name: str
    roles: List[str]
    phone_number: str
    profile_pic_url: Optional[str] = None
    date_joined: Optional[datetime] = None


#  Inputs ────────────────────────────────────────────────────────────────────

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


@strawberry.input
class UserFilteringInput(BaseFilteringInput):
    role_code: Optional[str] = None
