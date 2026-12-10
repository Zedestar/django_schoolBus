import strawberry
from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.accounts.profiles import PROFILE_RELATIONS
from apps.accounts.services.user_service import UserService
from apps.common.decorators.permissions import login_required
from apps.common.utils.errors import unexpected_error
from apps.dto.accounts_dto import UserFilteringInput, UserObject
from apps.dto.common.base import ListResponse, ResponseObjects, SingleResponse, build_list_response
from apps.dto_builders.accounts import AccountsBuilder

User = get_user_model()

USER_SORT = {
    "allowed": {"username": "username", "dateJoined": "date_joined"},
    "default": "-date_joined",
}


@strawberry.type
class Query:

    @strawberry.field(description="The signed-in user.")
    @login_required()
    def me(self, info: strawberry.Info) -> SingleResponse[UserObject]:
        user = UserService.get(info.context.user.unique_id)
        return SingleResponse(
            response=ResponseObjects.get_response(id=1),
            data=AccountsBuilder.get_user_data(user, info.context.request, viewer=user),
        )

    @strawberry.field(description="Users, filtered and paged.")
    @login_required(permissions=["user.view"])
    def get_users(self, info: strawberry.Info, filtering: UserFilteringInput | None = None) -> ListResponse[UserObject]:
        try:
            users = User.objects.select_related(*PROFILE_RELATIONS).prefetch_related("user_roles__role")
            if filtering:
                if filtering.is_active is not None:
                    users = users.filter(is_active=filtering.is_active)
                if filtering.role_code:
                    users = users.filter(
                        user_roles__role__code=filtering.role_code.strip().upper(), user_roles__is_active=True,
                    ).distinct()
                if filtering.search_term:
                    term = filtering.search_term.strip()
                    users = users.filter(
                        Q(username__icontains=term) | Q(first_name__icontains=term) | Q(last_name__icontains=term)
                        | Q(email__icontains=term) | Q(phone_number__icontains=term)
                    )
            return build_list_response(
                users, lambda u: AccountsBuilder.get_user_data(u, info.context.request, viewer=info.context.user),
                filtering, sort=USER_SORT,
            )
        except Exception:
            return unexpected_error(ListResponse, data=[])

    @strawberry.field(description="One user by uuid.")
    @login_required(permissions=["user.view"])
    def get_user(self, info: strawberry.Info, uuid: str) -> SingleResponse[UserObject]:
        try:
            user = UserService.get(uuid)
            return SingleResponse(
                response=ResponseObjects.get_response(id=1),
                data=AccountsBuilder.get_user_data(user, info.context.request, viewer=info.context.user),
            )
        except LookupError as e:
            return SingleResponse(response=ResponseObjects.get_response(id=9, message=str(e)))
        except Exception:
            return unexpected_error()
