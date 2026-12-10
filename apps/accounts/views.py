import strawberry
from django.core.exceptions import ValidationError
from strawberry.file_uploads import Upload

from apps.accounts.services.auth_service import AuthService
from apps.accounts.services.user_service import UserService
from apps.common.decorators.permissions import login_required
from apps.common.utils.errors import unexpected_error
from apps.dto.accounts_dto import AuthTokenObject, CreateUserInput, LoginInput, RefreshTokenInput, UserObject
from apps.dto.common.base import ResponseObjects, SingleResponse
from apps.dto_builders.accounts import AccountsBuilder


def _ok(data=None, response_id: int = 1, message: str = None):
    return SingleResponse(response=ResponseObjects.get_response(id=response_id, message=message), data=data)


def _fail(e: Exception):
    if isinstance(e, PermissionError):
        return SingleResponse(response=ResponseObjects.get_response(id=0, message=str(e)))
    if isinstance(e, LookupError):
        return SingleResponse(response=ResponseObjects.get_response(id=9, message=str(e)))
    if isinstance(e, ValidationError):
        message = "; ".join(e.messages) if hasattr(e, "messages") else str(e)
        return SingleResponse(response=ResponseObjects.get_response(id=2, message=message))
    return unexpected_error(where="accounts mutation")


def _client(info) -> tuple[str, str]:
    return info.context.ip_address, info.context.request.META.get("HTTP_USER_AGENT", "")


@strawberry.type
class Mutation:

    # ─── Registration ────────────────────────────────────────────────────────

    @strawberry.mutation(description="Register a parent, teacher in charge or driver. The profile picture is "
                                     "optional: send it as a multipart upload (JPEG, PNG or WEBP, at most 2 MB).")
    def create_user(self, info: strawberry.Info, input: CreateUserInput,
                    profile_pic: Upload | None = None) -> SingleResponse[UserObject]:
        try:
            user = UserService.create(
                username=input.username,
                email=input.email,
                password=input.password,
                role=input.role.value,
                phone_number=input.phone_number,
                first_name=input.first_name,
                last_name=input.last_name,
                profile_pic=profile_pic,
            )
            return _ok(AccountsBuilder.get_user_data(user, info.context.request), response_id=7)
        except Exception as e:
            return _fail(e)

    # ─── Sessions ────────────────────────────────────────────────────────────

    @strawberry.mutation(description="Sign in. Send the accessToken as \"Authorization: Bearer <token>\"; when it "
                                     "expires, swap the refreshToken for a new pair with refreshToken.")
    def login(self, info: strawberry.Info, input: LoginInput) -> SingleResponse[AuthTokenObject]:
        try:
            ip, agent = _client(info)
            tokens = AuthService.login(input.username, input.password, ip=ip, user_agent=agent)
            return _ok(AccountsBuilder.get_token_data(tokens, info.context.request))
        except Exception as e:
            return _fail(e)

    @strawberry.mutation(description="A new access and refresh token for a refresh token. The refresh token sent "
                                     "stops working; keep the new one.")
    def refresh_token(self, info: strawberry.Info, input: RefreshTokenInput) -> SingleResponse[AuthTokenObject]:
        try:
            ip, agent = _client(info)
            tokens = AuthService.refresh(input.refresh_token, ip=ip, user_agent=agent)
            return _ok(AccountsBuilder.get_token_data(tokens, info.context.request))
        except Exception as e:
            return _fail(e)

    @strawberry.mutation(description="Sign out of this device: the refresh token stops working.")
    def logout(self, info: strawberry.Info, input: RefreshTokenInput) -> SingleResponse[bool]:
        try:
            AuthService.logout(input.refresh_token)
            return _ok(True, message="Logged out.")
        except Exception as e:
            return _fail(e)

    @strawberry.mutation(description="Sign out of every device.")
    @login_required()
    def logout_everywhere(self, info: strawberry.Info) -> SingleResponse[int]:
        try:
            ended = AuthService.logout_everywhere(info.context.user)
            return _ok(ended, message=f"Logged out of {ended} session(s).")
        except Exception as e:
            return _fail(e)
