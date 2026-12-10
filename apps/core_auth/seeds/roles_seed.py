"""The system roles and the permissions each starts with. python manage.py seed_roles creates the roles and adds
any listed permission a role is missing; permissions an administrator added later are left alone."""
from apps.dto.enums import SystemRole

ROLES = {
    SystemRole.SCHOOL_ADMIN.value: {
        "name": "School Admin",
        "description": "Runs the school's account: users, roles, classes, buses, students and trips.",
        "allow_self_registration": False,
        "permissions": ["user.view", "user.create", "user.update", "role.view", "role.assign", "audit.view"],
    },
    SystemRole.TEACHER.value: {
        "name": "Teacher",
        "description": "Rides the bus and marks the students in and out.",
        "allow_self_registration": False,
        "permissions": ["user.view"],
    },
    SystemRole.DRIVER.value: {
        "name": "Driver",
        "description": "Drives the school bus.",
        "allow_self_registration": False,
        "permissions": [],
    },
    SystemRole.PARENT.value: {
        "name": "Parent",
        "description": "Follows their own children's trips.",
        "allow_self_registration": True,
        "permissions": [],
    },
}
