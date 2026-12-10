from typing import List

import strawberry
from django.db.models import Prefetch

from apps.common.decorators.permissions import login_required
from apps.common.utils.errors import unexpected_error
from apps.dto.common.base import ListResponse, ResponseObjects, SingleResponse
from apps.dto.core_auth_dto import MyAccessObject, PermissionObject, RoleObject
from apps.dto_builders.core_auth import CoreAuthBuilder


@strawberry.type
class Query:

    @strawberry.field(description="The signed-in user's roles and permissions.")
    @login_required()
    def my_access(self, info: strawberry.Info) -> SingleResponse[MyAccessObject]:
        return SingleResponse(
            response=ResponseObjects.get_response(id=1),
            data=CoreAuthBuilder.get_my_access_data(info.context.user),
        )

    @strawberry.field(description="Every active role with its permissions.")
    @login_required(permissions=["role.view"])
    def get_roles(self, info: strawberry.Info) -> ListResponse[RoleObject]:
        try:
            from apps.core_auth.models import Role, RolePermission

            roles = Role.objects.filter(is_active=True).prefetch_related(
                Prefetch("role_permissions",
                         queryset=RolePermission.objects.select_related("permission__group").order_by("permission__code"))
            ).order_by("name")
            return ListResponse(
                response=ResponseObjects.get_response(id=1),
                data=[CoreAuthBuilder.get_role_data(role) for role in roles],
            )
        except Exception:
            return unexpected_error(ListResponse, data=[])

    @strawberry.field(description="Every active permission.")
    @login_required(permissions=["role.view"])
    def get_permissions(self, info: strawberry.Info) -> ListResponse[PermissionObject]:
        try:
            from apps.core_auth.models import Permission

            permissions = Permission.objects.filter(is_active=True).select_related("group").order_by("code")
            return ListResponse(
                response=ResponseObjects.get_response(id=1),
                data=[CoreAuthBuilder.get_permission_data(p) for p in permissions],
            )
        except Exception:
            return unexpected_error(ListResponse, data=[])
