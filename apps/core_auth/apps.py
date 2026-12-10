from django.apps import AppConfig


class CoreAuthConfig(AppConfig):
    name = "apps.core_auth"
    label = "core_auth"

    def ready(self):
        from apps.core_auth import signals  # noqa: F401
