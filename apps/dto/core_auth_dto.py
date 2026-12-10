from typing import List, Optional

import strawberry

from .accounts_dto import UserObject
from .common.base import BaseObject


#  Outputs ───────────────────────────────────────────────────────────────────

@strawberry.type
class AuthTokenObject:
    access_token: str
    refresh_token: str
    expires_in: int = strawberry.field(description="Seconds until the access token expires.")
    user: UserObject
    token_type: str = "Bearer"


@strawberry.type
class PermissionObject(BaseObject):
    code: str
    name: str
    description: str = ""
    group: Optional[str] = None


@strawberry.type
class RoleObject(BaseObject):
    code: str
    name: str
    description: str = ""
    is_system: bool = False
    allow_self_registration: bool = False
    permissions: List[PermissionObject] = strawberry.field(default_factory=list)


@strawberry.type
class MyAccessObject:
    """What the signed-in user holds, for the app to show or hide screens. The backend checks again anyway."""
    roles: List[str]
    permissions: List[str]
    is_superuser: bool = False


#  Inputs ────────────────────────────────────────────────────────────────────

@strawberry.input
class LoginInput:
    username: str
    password: str


@strawberry.input
class RefreshTokenInput:
    refresh_token: str


@strawberry.input
class UserRoleInput:
    user_uuid: str
    role_code: str
