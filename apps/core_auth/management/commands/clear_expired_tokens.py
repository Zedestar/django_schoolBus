from django.core.management.base import BaseCommand

from apps.core_auth.services.auth_service import AuthService


class Command(BaseCommand):
    help = "Delete refresh tokens that expired more than a day ago. Run it daily (cron)."

    def handle(self, *args, **options):
        self.stdout.write(f"Deleted {AuthService.clear_expired()} expired refresh token(s).")
