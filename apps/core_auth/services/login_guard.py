"""Counts failed logins and locks accounts, for the API and the admin alike (see backends.py and signals.py).

Real accounts keep their count in UserSecurityState. Usernames that match no account are counted in the cache the
same way, so the replies never tell an attacker which usernames exist."""
import math
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import timezone

from apps.common.utils.utils import get_client_ip
from apps.dto.enums import LoginStatus

User = get_user_model()


def _client(request) -> tuple:
    if request is None:
        return None, ""
    return get_client_ip(request) or None, request.META.get("HTTP_USER_AGENT", "")[:500]


def _minutes_until(moment) -> int:
    return max(1, math.ceil((moment - timezone.now()).total_seconds() / 60))


class LoginGuard:

    @staticmethod
    def _state(username):
        """(user, UserSecurityState) for a real account; (None, None) otherwise."""
        from apps.core_auth.models import UserSecurityState

        user = User.objects.filter(username=(username or "").strip()).first()
        if user is None:
            return None, None
        state, _ = UserSecurityState.objects.get_or_create(user=user, defaults={"created_by": user})
        return user, state

    @staticmethod
    def _cache_key(username) -> str:
        return f"login_guard:{(username or '').strip().lower()}"

    @classmethod
    def minutes_locked(cls, username) -> int:
        """Minutes until the username may try again; 0 when it is not locked. Unlocks an expired lock."""
        _, state = cls._state(username)
        if state is not None:
            if not state.is_locked:
                return 0
            if state.locked_until and state.locked_until > timezone.now():
                return _minutes_until(state.locked_until)
            state.unlock()
            return 0
        entry = cache.get(cls._cache_key(username))
        if entry and entry.get("locked_until") and entry["locked_until"] > timezone.now():
            return _minutes_until(entry["locked_until"])
        return 0

    @classmethod
    def attempts_left(cls, username) -> int:
        _, state = cls._state(username)
        failed = state.failed_attempts if state else (cache.get(cls._cache_key(username)) or {}).get("failed", 0)
        return max(0, settings.LOGIN_MAX_FAILED_ATTEMPTS - failed)

    @classmethod
    def record_failure(cls, username, request=None):
        """One failed attempt. While the account is locked the attempt is only audited: it does not extend the
        lock."""
        from apps.core_auth.models import UserLoginAudit

        ip, agent = _client(request)
        locked = cls.minutes_locked(username) > 0
        user, state = cls._state(username)
        if not locked:
            locked_until = timezone.now() + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
            if state is not None:
                state.failed_attempts += 1
                if state.failed_attempts >= settings.LOGIN_MAX_FAILED_ATTEMPTS:
                    state.is_locked, state.locked_at, state.locked_until = True, timezone.now(), locked_until
                state.save(update_fields=["failed_attempts", "is_locked", "locked_at", "locked_until", "updated_at"])
            else:
                key = cls._cache_key(username)
                entry = cache.get(key) or {"failed": 0, "locked_until": None}
                entry["failed"] += 1
                if entry["failed"] >= settings.LOGIN_MAX_FAILED_ATTEMPTS:
                    entry["locked_until"] = locked_until
                cache.set(key, entry, timeout=settings.LOGIN_LOCKOUT_MINUTES * 60)
        UserLoginAudit.objects.create(
            user=user, username=(username or "")[:150], ip_address=ip, user_agent=agent,
            status=LoginStatus.LOCKED.value if locked else LoginStatus.FAILED.value,
        )

    @classmethod
    def record_success(cls, user, request=None):
        from apps.core_auth.models import UserLoginAudit, UserSecurityState

        ip, agent = _client(request)
        state, _ = UserSecurityState.objects.get_or_create(user=user, defaults={"created_by": user})
        state.failed_attempts, state.is_locked, state.locked_at, state.locked_until = 0, False, None, None
        state.last_login_ip = ip
        state.save(update_fields=[
            "failed_attempts", "is_locked", "locked_at", "locked_until", "last_login_ip", "updated_at",
        ])
        UserLoginAudit.objects.create(
            user=user, username=user.username, status=LoginStatus.SUCCESS.value, ip_address=ip, user_agent=agent,
        )
