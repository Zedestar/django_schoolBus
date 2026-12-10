import strawberry
from django.core.exceptions import ValidationError
from strawberry.file_uploads import Upload

from apps.accounts.services.profile_service import ProfileService
from apps.accounts.services.user_service import UserService
from apps.common.decorators.permissions import login_required
from apps.common.utils.errors import unexpected_error
from apps.dto.accounts_dto import CreateUserInput, GeneralProfileInput, UpdateProfileInput, UserObject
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


def _general(general: GeneralProfileInput | None) -> dict:
    if general is None:
        return {}
    values = {f: getattr(general, f) for f in ("middle_name", "gender", "date_of_birth", "national_id",
                                               "alternative_phone", "address")}
    if values["gender"] is not None:
        values["gender"] = values["gender"].value
    return values


def _by_type(input: UpdateProfileInput) -> dict:
    by_type = {}
    for attr, profile_type in (("parent", "PARENT"), ("teacher", "TEACHER"), ("driver", "DRIVER"),
                               ("school_admin", "SCHOOL_ADMIN")):
        section = getattr(input, attr)
        if section is not None:
            values = {k: v for k, v in vars(section).items()}
            if values.get("license_class") is not None:
                values["license_class"] = values["license_class"].value
            by_type[profile_type] = values
    return by_type


def _update_profile(info, user, input: UpdateProfileInput, profile_pic):
    general = _general(input.general)
    if profile_pic is not None:
        general["profile_pic"] = profile_pic
    ProfileService.update(user, general=general, by_type=_by_type(input), actor=info.context.user)
    user = UserService.get(user.unique_id)
    return _ok(AccountsBuilder.get_user_data(user, info.context.request, viewer=info.context.user))


@strawberry.type
class Mutation:

    @strawberry.mutation(description="Create an account and its profile. Signed out, anyone may register as a "
                                     "PARENT; holders of user.create may create accounts with any role whose "
                                     "permissions they hold. The profile picture is optional: a multipart upload "
                                     "(JPEG, PNG or WEBP, at most 2 MB).")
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
                general=_general(input.profile),
                actor=info.context.user,
            )
            user = UserService.get(user.unique_id)
            viewer = info.context.user if info.context.user else user
            return _ok(AccountsBuilder.get_user_data(user, info.context.request, viewer=viewer), response_id=7)
        except Exception as e:
            return _fail(e)

    @strawberry.mutation(description="Update your own profiles. The general information goes to all of them.")
    @login_required()
    def update_my_profile(self, info: strawberry.Info, input: UpdateProfileInput,
                          profile_pic: Upload | None = None) -> SingleResponse[UserObject]:
        try:
            return _update_profile(info, info.context.user, input, profile_pic)
        except Exception as e:
            return _fail(e)

    @strawberry.mutation(description="Update another user's profiles.")
    @login_required(permissions=["user.update"])
    def update_user_profile(self, info: strawberry.Info, user_uuid: str, input: UpdateProfileInput,
                            profile_pic: Upload | None = None) -> SingleResponse[UserObject]:
        try:
            return _update_profile(info, UserService.get(user_uuid), input, profile_pic)
        except Exception as e:
            return _fail(e)
