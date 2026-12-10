from apps.dto.accounts_dto import AuthTokenObject, UserObject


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
            role=user.role,
            phone_number=user.phone_number,
            profile_pic_url=picture,
            date_joined=user.date_joined,
        )

    @classmethod
    def get_token_data(cls, tokens: dict, request=None) -> AuthTokenObject:
        return AuthTokenObject(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            expires_in=tokens["expires_in"],
            user=cls.get_user_data(tokens["user"], request),
        )
