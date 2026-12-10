from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from apps.common.models import BaseModel
from apps.common.utils.generators import generate_64bit_int_uuid
from apps.dto.enums import LoginStatus, UserRole


class User(AbstractUser):
    """A person who signs in: a parent, the teacher in charge or a driver."""

    unique_id = models.BigIntegerField(default=generate_64bit_int_uuid, editable=False, unique=True, db_index=True)
    role = models.CharField(max_length=20, choices=UserRole.choices())
    phone_number = models.CharField(max_length=15)
    profile_pic = models.ImageField(upload_to="profile_pics", null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_user"
        verbose_name_plural = "USERS"

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class RefreshToken(BaseModel):
    """One sign-in session. Only a hash of the token is kept, so a leaked database does not leak live sessions.
    Each refresh revokes the token and points replaced_by at the new one; reusing a revoked token ends every
    session of the user, since it means the token was stolen."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="refresh_tokens")
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    is_revoked = models.BooleanField(default=False)
    replaced_by = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="replaces",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default="")

    class Meta:
        db_table = "accounts_refresh_token"
        verbose_name_plural = "REFRESH TOKENS"

    def __str__(self):
        return f"{self.user.username} until {self.expires_at:%Y-%m-%d %H:%M}"

    @property
    def is_valid(self) -> bool:
        return not self.is_revoked and timezone.now() < self.expires_at


class UserSecurityState(BaseModel):
    """Failed logins of one user. After LOGIN_MAX_FAILED_ATTEMPTS in a row the account is locked until
    locked_until; it unlocks by itself after that, or when an administrator unlocks it."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="security_state")
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    is_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "accounts_user_security_state"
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

    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="login_audits")
    username = models.CharField(max_length=150)
    status = models.CharField(max_length=10, choices=LoginStatus.choices())
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "accounts_user_login_audit"
        verbose_name_plural = "USER LOGIN AUDITS"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.username} {self.status} at {self.created_at:%Y-%m-%d %H:%M}"
