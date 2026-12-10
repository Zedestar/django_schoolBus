from django.contrib.auth.backends import ModelBackend

from apps.core_auth.services.login_guard import LoginGuard


class LockoutModelBackend(ModelBackend):
    """Django's username and password check, refused while the username is locked, even with the right password.
    A refusal still sends user_login_failed, which signals.py audits."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username and LoginGuard.minutes_locked(username):
            return None
        return super().authenticate(request, username=username, password=password, **kwargs)
