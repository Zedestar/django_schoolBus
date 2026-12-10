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

class SystemRole(BaseChoiceEnum):
    """Codes of the seeded roles (core_auth.Role.code) that the code refers to by name."""
    SCHOOL_ADMIN = "SCHOOL_ADMIN"
    TEACHER = "TEACHER"
    DRIVER = "DRIVER"
    PARENT = "PARENT"


class LoginStatus(BaseChoiceEnum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    LOCKED = "LOCKED"


#  Audit ─────────────────────────────────────────────────────────────────────

class AuditAction(BaseChoiceEnum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
