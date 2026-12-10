"""Every failed login, from the API or the admin, goes through authenticate(), which sends user_login_failed.
Admin logins also send user_logged_in; the API records its successful logins itself (AuthService.login)."""
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from apps.accounts.services.login_guard import LoginGuard


@receiver(user_login_failed)
def on_login_failed(sender, credentials, request=None, **kwargs):
    LoginGuard.record_failure(credentials.get("username", ""), request)


@receiver(user_logged_in)
def on_logged_in(sender, request, user, **kwargs):
    LoginGuard.record_success(user, request)
