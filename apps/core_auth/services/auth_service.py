"""Signing in and out. login and refresh return the same dict: access_token, refresh_token, expires_in and user.
Refusals raise PermissionError with a message that is safe to show."""
import hashlib
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from django.db import transaction
from django.utils import timezone

from apps.common.utils.generators import generate_token

from .jwt_service import JWTService
from .login_guard import LoginGuard

INVALID_LOGIN = "Invalid username or password. {left} attempt(s) left before the account is locked."
LOCKED = "Too many failed login attempts. Try again in {minutes} minute(s)."
INVALID_REFRESH = "Your session has ended. Please log in again."


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:

    @staticmethod
    def _issue(user, ip: str = "", user_agent: str = ""):
        """A new refresh token row and the tokens to hand out."""
        from apps.core_auth.models import RefreshToken

        raw = generate_token(48)
        row = RefreshToken.objects.create(
            user=user,
            token_hash=_hash(raw),
            expires_at=timezone.now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRY_DAYS),
            ip_address=ip or None,
            user_agent=user_agent[:500],
            created_by=user,
        )
        tokens = {
            "access_token": JWTService.generate_access_token(user),
            "refresh_token": raw,
            "expires_in": settings.TOKEN_EXPIRY_MINUTES * 60,
            "user": user,
        }
        return row, tokens

    @classmethod
    def login(cls, request, username: str, password: str) -> dict:
        """Tokens for a right username and password. A wrong one says how many tries are left before the account
        locks; a locked one says when to try again. Unknown usernames get the same answers (see LoginGuard)."""
        from apps.common.utils.utils import get_client_ip

        username = (username or "").strip()
        user = authenticate(request, username=username, password=password or "")
        if user is None:  # the failure is counted by the user_login_failed signal
            minutes = LoginGuard.minutes_locked(username)
            if minutes:
                raise PermissionError(LOCKED.format(minutes=minutes))
            raise PermissionError(INVALID_LOGIN.format(left=LoginGuard.attempts_left(username)))

        LoginGuard.record_success(user, request)
        update_last_login(None, user)
        return cls._issue(user, get_client_ip(request), request.META.get("HTTP_USER_AGENT", ""))[1]

    @classmethod
    def refresh(cls, refresh_token: str, ip: str = "", user_agent: str = "") -> dict:
        """Swaps a refresh token for a new pair; the old one stops working."""
        from apps.core_auth.models import RefreshToken

        # Refusals are raised after the transaction: raising inside it would roll back the logout_everywhere.
        refusal = None
        with transaction.atomic():
            row = (
                RefreshToken.objects.select_for_update().select_related("user")
                .filter(token_hash=_hash(refresh_token or "")).first()
            )
            if row is None:
                refusal = INVALID_REFRESH
            elif row.is_revoked and row.replaced_by_id:
                # An already-rotated token came back: someone else holds a copy. End every session of this user.
                cls.logout_everywhere(row.user)
                refusal = INVALID_REFRESH
            elif not row.is_valid or not row.user.is_active:
                refusal = INVALID_REFRESH
            else:
                new_row, tokens = cls._issue(row.user, ip, user_agent)
                row.is_revoked = True
                row.replaced_by = new_row
                row.save(update_fields=["is_revoked", "replaced_by", "updated_at"])

        if refusal:
            raise PermissionError(refusal)
        return tokens

    @staticmethod
    def logout(refresh_token: str) -> bool:
        from apps.core_auth.models import RefreshToken

        return RefreshToken.objects.filter(token_hash=_hash(refresh_token or ""), is_revoked=False).update(
            is_revoked=True, updated_at=timezone.now(),
        ) > 0

    @staticmethod
    def logout_everywhere(user) -> int:
        return user.refresh_tokens.filter(is_revoked=False).update(is_revoked=True, updated_at=timezone.now())

    @staticmethod
    def clear_expired() -> int:
        """Deletes refresh tokens that expired more than a day ago."""
        from apps.core_auth.models import RefreshToken

        return RefreshToken.objects.filter(expires_at__lt=timezone.now() - timedelta(days=1)).delete()[0]
