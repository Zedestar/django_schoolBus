import strawberry
from django.core.exceptions import ValidationError
from strawberry.file_uploads import Upload

from apps.accounts.services.user_service import UserService
from apps.common.utils.errors import unexpected_error
from apps.dto.accounts_dto import CreateUserInput, UserObject
from apps.dto.common.base import ResponseObjects, SingleResponse
from apps.dto_builders.accounts import AccountsBuilder


def _ok(data, response_id: int = 1):
    return SingleResponse(response=ResponseObjects.get_response(id=response_id), data=data)


def _fail(e: Exception):
    if isinstance(e, PermissionError):
        return SingleResponse(response=ResponseObjects.get_response(id=10, message=str(e)))
    if isinstance(e, LookupError):
        return SingleResponse(response=ResponseObjects.get_response(id=9, message=str(e)))
    if isinstance(e, ValidationError):
        message = "; ".join(e.messages) if hasattr(e, "messages") else str(e)
        return SingleResponse(response=ResponseObjects.get_response(id=2, message=message))
    return unexpected_error(where="accounts mutation")


@strawberry.type
class Mutation:

    @strawberry.mutation(description="Create an account. Signed out, anyone may register as a PARENT; holders of "
                                     "user.create may create accounts with any role whose permissions they hold. "
                                     "The profile picture is optional: a multipart upload (JPEG, PNG or WEBP, at "
                                     "most 2 MB).")
    def create_user(self, info: strawberry.Info, input: CreateUserInput,
                    profile_pic: Upload | None = None) -> SingleResponse[UserObject]:
        try:
            user = UserService.create(
                username=input.username,
                email=input.email,
                password=input.password,
                role_code=input.role_code,
                phone_number=input.phone_number,
                first_name=input.first_name,
                last_name=input.last_name,
                profile_pic=profile_pic,
                actor=info.context.user,
            )
            user = UserService.get(user.unique_id)
            return _ok(AccountsBuilder.get_user_data(user, info.context.request), response_id=7)
        except Exception as e:
            return _fail(e)
