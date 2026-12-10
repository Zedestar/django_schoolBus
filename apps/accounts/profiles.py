"""Which profile each type of user has. A user's type is their role: giving a role gives the matching profile."""
from apps.dto.enums import SystemRole

from .models import DriverProfile, ParentProfile, SchoolAdminProfile, TeacherProfile

PROFILE_MODELS = {
    SystemRole.PARENT.value: ParentProfile,
    SystemRole.TEACHER.value: TeacherProfile,
    SystemRole.DRIVER.value: DriverProfile,
    SystemRole.SCHOOL_ADMIN.value: SchoolAdminProfile,
}


def profile_model_for_role(role_code: str):
    """The profile class for a role code, or None for roles without a profile (e.g. custom roles)."""
    return PROFILE_MODELS.get(role_code)


def get_profiles(user, active_only: bool = True) -> list:
    """Every profile the user has, in PROFILE_MODELS order."""
    profiles = []
    for model in PROFILE_MODELS.values():
        profile = getattr(user, model._meta.model_name, None)
        if profile is not None and (profile.is_active or not active_only):
            profiles.append(profile)
    return profiles


PROFILE_RELATIONS = [model._meta.model_name for model in PROFILE_MODELS.values()]
