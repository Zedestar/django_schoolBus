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


class Gender(BaseChoiceEnum):
    MALE = "MALE"
    FEMALE = "FEMALE"


class DrivingLicenseClass(BaseChoiceEnum):
    """Tanzanian driving licence classes a school bus driver may hold."""
    C = "C"      # passenger vehicles
    C1 = "C1"    # passenger vehicles, 15 to 30 seats
    C2 = "C2"    # passenger vehicles, 31 to 50 seats
    C3 = "C3"    # passenger vehicles, more than 50 seats
    D = "D"      # light passenger and goods vehicles
    E = "E"      # heavy goods vehicles


class LoginStatus(BaseChoiceEnum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    LOCKED = "LOCKED"


#  Audit ─────────────────────────────────────────────────────────────────────

class AuditAction(BaseChoiceEnum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
