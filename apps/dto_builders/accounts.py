from apps.dto.accounts_dto import UserObject


class AccountsBuilder:

    @staticmethod
    def get_user_data(user, request=None) -> UserObject:
        """A user as the API shows it. With the request, the profile picture is a full URL."""
        picture = None
        if user.profile_pic:
            picture = request.build_absolute_uri(user.profile_pic.url) if request else user.profile_pic.url
        return UserObject(
            uuid=str(user.unique_id),
            is_active=user.is_active,
            created_at=user.date_joined,
            username=user.username,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            full_name=user.get_full_name() or user.username,
            roles=[r.role.code for r in user.user_roles.all() if r.is_active and r.role.is_active],
            phone_number=user.phone_number,
            profile_pic_url=picture,
            date_joined=user.date_joined,
        )
