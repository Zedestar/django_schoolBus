from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import BaseModel
from apps.dto.enums import LoginStatus

#  Roles & Permissions ──────────────────────────────────────────────────────

class PermissionGroup(BaseModel):
    """A heading permissions are listed under, e.g. "Users"."""

    name = models.CharField(unique=True, max_length=100)
    description = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "permission_group"
        verbose_name_plural = "PERMISSION GROUPS"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Permission(BaseModel):
    """One thing the system checks before doing it, e.g. user.create. Seeded from seeds/permissions_seed.py."""

    code = models.CharField(unique=True, max_length=100)
    name = models.CharField(max_length=255)
    description = models.CharField(max_length=500, blank=True, default="")
    group = models.ForeignKey(PermissionGroup, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="permissions")

    class Meta:
        db_table = "permission"
        verbose_name_plural = "PERMISSIONS"
        ordering = ["code"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Role(BaseModel):
    """A named set of permissions given to users, e.g. TEACHER. System roles are seeded and cannot be deleted."""

    code = models.CharField(unique=True, max_length=50)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=500, blank=True, default="")
    is_system = models.BooleanField(default=False)
    allow_self_registration = models.BooleanField(
        default=False, help_text="Anyone may register with this role without being signed in (e.g. PARENT).",
    )

    class Meta:
        db_table = "role"
        verbose_name_plural = "ROLES"
        ordering = ["name"]

    def __str__(self):
        return self.name


class RolePermission(BaseModel):
    """A permission a role grants."""

    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="role_permissions")

    class Meta:
        db_table = "role_permission"
        verbose_name_plural = "ROLE PERMISSIONS"
        constraints = [models.UniqueConstraint(fields=["role", "permission"], name="unique_role_permission")]

    def __str__(self):
        return f"{self.role} -> {self.permission.code}"


class UserRole(BaseModel):
    """A role a user holds. Removing a role sets is_active=False, so the history stays."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="user_roles")

    class Meta:
        db_table = "user_role"
        verbose_name_plural = "USER ROLES"
        constraints = [models.UniqueConstraint(fields=["user", "role"], name="unique_user_role")]

    def __str__(self):
        return f"{self.user} -> {self.role}"


#  Sessions & Login Security ────────────────────────────────────────────────

class RefreshToken(BaseModel):
    """One sign-in session. Only a hash of the token is kept, so a leaked database does not leak live sessions.
    Each refresh revokes the token and points replaced_by at the new one; reusing a revoked token ends every
    session of the user, since it means the token was stolen."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="refresh_tokens")
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    is_revoked = models.BooleanField(default=False)
    replaced_by = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="replaces",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default="")

    class Meta:
        db_table = "refresh_token"
        verbose_name_plural = "REFRESH TOKENS"

    def __str__(self):
        return f"{self.user.username} until {self.expires_at:%Y-%m-%d %H:%M}"

    @property
    def is_valid(self) -> bool:
        return not self.is_revoked and timezone.now() < self.expires_at


class UserSecurityState(BaseModel):
    """Failed logins of one user. After LOGIN_MAX_FAILED_ATTEMPTS in a row the account is locked until
    locked_until; it unlocks by itself after that, or when an administrator unlocks it."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="security_state")
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    is_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "user_security_state"
        verbose_name_plural = "USER SECURITY STATES"

    def __str__(self):
        return f"{self.user.username}: {'locked' if self.is_locked else 'open'}, {self.failed_attempts} failed"

    def unlock(self):
        self.failed_attempts = 0
        self.is_locked = False
        self.locked_at = None
        self.locked_until = None
        self.save(update_fields=["failed_attempts", "is_locked", "locked_at", "locked_until", "updated_at"])


class UserLoginAudit(models.Model):
    """Every login attempt, kept for investigation. user is empty when the username matched no account."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="login_audits")
    username = models.CharField(max_length=150)
    status = models.CharField(max_length=10, choices=LoginStatus.choices())
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "user_login_audit"
        verbose_name_plural = "USER LOGIN AUDITS"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.username} {self.status} at {self.created_at:%Y-%m-%d %H:%M}"
