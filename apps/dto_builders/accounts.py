from apps.accounts.profiles import get_profiles
from apps.dto.accounts_dto import (
    DriverDetailsObject, ParentDetailsObject, ProfileObject, SchoolAdminDetailsObject, TeacherDetailsObject,
    UserObject,
)


def _picture_url(profile, request):
    if not profile.profile_pic:
        return None
    return request.build_absolute_uri(profile.profile_pic.url) if request else profile.profile_pic.url


def _details(profile) -> dict:
    kind = profile.PROFILE_TYPE
    if kind == "PARENT":
        return {"parent": ParentDetailsObject(occupation=profile.occupation, workplace=profile.workplace)}
    if kind == "TEACHER":
        return {"teacher": TeacherDetailsObject(employee_number=profile.employee_number,
                                                tsc_number=profile.tsc_number, qualification=profile.qualification)}
    if kind == "DRIVER":
        return {"driver": DriverDetailsObject(
            license_number=profile.license_number, license_class=profile.license_class,
            license_expiry_date=profile.license_expiry_date, years_of_experience=profile.years_of_experience,
            is_license_valid=profile.is_license_valid,
        )}
    if kind == "SCHOOL_ADMIN":
        return {"school_admin": SchoolAdminDetailsObject(employee_number=profile.employee_number,
                                                         position=profile.position)}
    return {}


class AccountsBuilder:

    @staticmethod
    def get_profile_data(profile, request=None, show_private: bool = False) -> ProfileObject:
        return ProfileObject(
            uuid=str(profile.unique_id),
            is_active=profile.is_active,
            created_at=profile.created_at,
            profile_type=profile.PROFILE_TYPE,
            email=profile.user.email,
            is_email_verified=profile.user.is_email_verified,
            phone_number=profile.user.phone_number,
            is_phone_verified=profile.user.is_phone_verified,
            middle_name=profile.middle_name,
            gender=profile.gender,
            date_of_birth=profile.date_of_birth,
            age=profile.age,
            profile_pic_url=_picture_url(profile, request),
            national_id=profile.national_id if show_private else None,
            alternative_phone=profile.alternative_phone,
            address=profile.address,
            **_details(profile),
        )

    @classmethod
    def get_user_data(cls, user, request=None, viewer=None) -> UserObject:
        """A user as the API shows it. viewer: who is asking; private fields (NIDA) only for the user themself and
        holders of user.update."""
        from apps.core_auth.services.permission_service import has_permission

        show_private = viewer is not None and (viewer.pk == user.pk or has_permission(viewer, "user.update"))
        profiles = get_profiles(user)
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
            is_email_verified=user.is_email_verified,
            is_phone_verified=user.is_phone_verified,
            profile_pic_url=next((_picture_url(p, request) for p in profiles if p.profile_pic), None),
            date_joined=user.date_joined,
            profiles=[cls.get_profile_data(p, request, show_private) for p in profiles],
        )
