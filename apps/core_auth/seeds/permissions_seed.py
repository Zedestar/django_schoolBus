"""Every permission the code checks, by group. Adding a feature: add its permissions here and run
python manage.py seed_permissions (it only adds and updates; it never deletes)."""

PERMISSIONS = {
    "Users": [
        ("user.view", "View users", "See the list of users and their details."),
        ("user.create", "Create users", "Create accounts with any role, not only self-registered parents."),
        ("user.update", "Update users", "Change other users' profiles and see their private details (NIDA)."),
    ],
    "Roles & Permissions": [
        ("role.view", "View roles", "See roles and the permissions they grant."),
        ("role.assign", "Assign roles", "Give users roles and take them away."),
    ],
    "Audit": [
        ("audit.view", "View audit logs", "See who created, changed or deleted what, and when."),
    ],
}
