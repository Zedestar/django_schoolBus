from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core_auth.seeds.permissions_seed import PERMISSIONS


class Command(BaseCommand):
    help = "Create or update the permissions listed in core_auth/seeds/permissions_seed.py."

    @transaction.atomic
    def handle(self, *args, **options):
        from apps.core_auth.models import Permission, PermissionGroup

        created = updated = 0
        for group_name, permissions in PERMISSIONS.items():
            group, _ = PermissionGroup.objects.get_or_create(name=group_name)
            for code, name, description in permissions:
                _, was_created = Permission.objects.update_or_create(
                    code=code, defaults={"name": name, "description": description, "group": group},
                )
                created += was_created
                updated += not was_created
        self.stdout.write(self.style.SUCCESS(f"Permissions: {created} created, {updated} updated."))
