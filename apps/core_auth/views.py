import strawberry
from django.core.exceptions import ValidationError

from apps.accounts.services.user_service import UserService
from apps.common.decorators.permissions import login_required
from apps.common.utils.errors import unexpected_error
from apps.core_auth.services.auth_service import AuthService
from apps.core_auth.services.role_service import RoleService
from apps.dto.accounts_dto import UserObject
from apps.dto.common.base import ResponseObjects, SingleResponse
from apps.dto.core_auth_dto import (
    AuthTokenObject,
    LoginInput,
    RefreshTokenInput,
    UserRoleInput,
)
from apps.dto_builders.accounts import AccountsBuilder
from apps.dto_builders.core_auth import CoreAuthBuilder


def _ok(data=None, message: str = None):
    return SingleResponse(response=ResponseObjects.get_response(id=1, message=message), data=data)


def _fail(e: Exception, denied_id: int = 10):
    """denied_id: the response id for a PermissionError: 0 for sign-in failures, 10 for "not allowed"."""
    if isinstance(e, PermissionError):
        return SingleResponse(response=ResponseObjects.get_response(id=denied_id, message=str(e)))
    if isinstance(e, LookupError):
        return SingleResponse(response=ResponseObjects.get_response(id=9, message=str(e)))
    if isinstance(e, ValidationError):
        message = "; ".join(e.messages) if hasattr(e, "messages") else str(e)
        return SingleResponse(response=ResponseObjects.get_response(id=2, message=message))
    return unexpected_error(where="core_auth mutation")


def _client(info) -> tuple[str, str]:
    return info.context.ip_address, info.context.request.META.get("HTTP_USER_AGENT", "")


@strawberry.type
class Mutation:

    # ─── Sessions ────────────────────────────────────────────────────────────

    @strawberry.mutation(description="Sign in. Send the accessToken as \"Authorization: Bearer <token>\"; when it "
                                     "expires, swap the refreshToken for a new pair with refreshToken.")
    def login(self, info: strawberry.Info, input: LoginInput) -> SingleResponse[AuthTokenObject]:
        try:
            tokens = AuthService.login(info.context.request, input.username, input.password)
            return _ok(CoreAuthBuilder.get_token_data(tokens, info.context.request))
        except Exception as e:
            return _fail(e, denied_id=0)

    @strawberry.mutation(description="A new access and refresh token for a refresh token. The refresh token sent "
                                     "stops working; keep the new one.")
    def refresh_token(self, info: strawberry.Info, input: RefreshTokenInput) -> SingleResponse[AuthTokenObject]:
        try:
            ip, agent = _client(info)
            tokens = AuthService.refresh(input.refresh_token, ip=ip, user_agent=agent)
            return _ok(CoreAuthBuilder.get_token_data(tokens, info.context.request))
        except Exception as e:
            return _fail(e, denied_id=0)

    @strawberry.mutation(description="Sign out of this device: the refresh token stops working.")
    def logout(self, info: strawberry.Info, input: RefreshTokenInput) -> SingleResponse[bool]:
        try:
            AuthService.logout(input.refresh_token)
            return _ok(True, message="Logged out.")
        except Exception as e:
            return _fail(e, denied_id=0)

    @strawberry.mutation(description="Sign out of every device.")
    @login_required()
    def logout_everywhere(self, info: strawberry.Info) -> SingleResponse[int]:
        try:
            ended = AuthService.logout_everywhere(info.context.user)
            return _ok(ended, message=f"Logged out of {ended} session(s).")
        except Exception as e:
            return _fail(e)

    # ─── Roles ───────────────────────────────────────────────────────────────

    @strawberry.mutation(description="Give a user a role. Only roles whose permissions you all hold; not to yourself.")
    @login_required(permissions=["role.assign"])
    def assign_user_role(self, info: strawberry.Info, input: UserRoleInput) -> SingleResponse[UserObject]:
        try:
            user = UserService.get(input.user_uuid)
            RoleService.assign(user=user, role=RoleService.get_role(input.role_code), actor=info.context.user)
            user = UserService.get(user.unique_id)  # reload: the roles prefetched above are stale now
            return _ok(AccountsBuilder.get_user_data(user, info.context.request, viewer=info.context.user))
        except Exception as e:
            return _fail(e)

    @strawberry.mutation(description="Take a role from a user. Same limits as assignUserRole.")
    @login_required(permissions=["role.assign"])
    def remove_user_role(self, info: strawberry.Info, input: UserRoleInput) -> SingleResponse[UserObject]:
        try:
            user = UserService.get(input.user_uuid)
            RoleService.remove(user=user, role=RoleService.get_role(input.role_code), actor=info.context.user)
            user = UserService.get(user.unique_id)  # reload: the roles prefetched above are stale now
            return _ok(AccountsBuilder.get_user_data(user, info.context.request, viewer=info.context.user))
        except Exception as e:
            return _fail(e)
