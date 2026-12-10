from apps.core_auth.services.permission_service import user_permissions, user_role_codes
from apps.dto.core_auth_dto import AuthTokenObject, MyAccessObject, PermissionObject, RoleObject
from apps.dto_builders.accounts import AccountsBuilder


class CoreAuthBuilder:

    @staticmethod
    def get_token_data(tokens: dict, request=None) -> AuthTokenObject:
        from apps.accounts.services.user_service import UserService

        user = UserService.get(tokens["user"].unique_id)
        return AuthTokenObject(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            expires_in=tokens["expires_in"],
            user=AccountsBuilder.get_user_data(user, request, viewer=user),
        )

    @staticmethod
    def get_permission_data(permission) -> PermissionObject:
        return PermissionObject(
            uuid=str(permission.unique_id),
            is_active=permission.is_active,
            created_at=permission.created_at,
            code=permission.code,
            name=permission.name,
            description=permission.description,
            group=permission.group.name if permission.group else None,
        )

    @classmethod
    def get_role_data(cls, role) -> RoleObject:
        """Expects role_permissions__permission__group prefetched."""
        return RoleObject(
            uuid=str(role.unique_id),
            is_active=role.is_active,
            created_at=role.created_at,
            code=role.code,
            name=role.name,
            description=role.description,
            is_system=role.is_system,
            allow_self_registration=role.allow_self_registration,
            permissions=[
                cls.get_permission_data(rp.permission) for rp in role.role_permissions.all()
                if rp.is_active and rp.permission.is_active
            ],
        )

    @staticmethod
    def get_my_access_data(user) -> MyAccessObject:
        return MyAccessObject(
            roles=user_role_codes(user),
            permissions=sorted(user_permissions(user)),
            is_superuser=user.is_superuser,
        )
