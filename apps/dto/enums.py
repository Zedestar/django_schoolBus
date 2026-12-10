import enum


class BaseChoiceEnum(enum.Enum):
    @classmethod
    def choices(cls):
        """For Django model field choices."""
        return [(item.value, item.name.replace("_", " ").title()) for item in cls]

    @classmethod
    def dict(cls):
        """For UI / metadata / dropdowns."""
        return [{"value": item.value, "name": item.name} for item in cls]

    @classmethod
    def values(cls):
        return [item.value for item in cls]


#  Users ─────────────────────────────────────────────────────────────────────

class UserRole(BaseChoiceEnum):
    PARENT = "PARENT"
    TEACHER_IN_CHARGE = "TEACHER_IN_CHARGE"
    DRIVER = "DRIVER"


class LoginStatus(BaseChoiceEnum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    LOCKED = "LOCKED"
