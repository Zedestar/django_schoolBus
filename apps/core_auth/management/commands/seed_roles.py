from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core_auth.seeds.roles_seed import ROLES


class Command(BaseCommand):
    help = "Create the system roles in core_auth/seeds/roles_seed.py and add any permission they are missing."

    @transaction.atomic
    def handle(self, *args, **options):
        from apps.core_auth.models import Permission, Role, RolePermission

        call_command("seed_permissions", stdout=self.stdout)
        for code, spec in ROLES.items():
            role, created = Role.objects.update_or_create(
                code=code,
                defaults={
                    "name": spec["name"], "description": spec["description"], "is_system": True,
                    "allow_self_registration": spec["allow_self_registration"],
                },
            )
            added = 0
            for permission in Permission.objects.filter(code__in=spec["permissions"]):
                link, was_created = RolePermission.objects.get_or_create(role=role, permission=permission)
                if not was_created and not link.is_active:
                    link.is_active = True
                    link.save(update_fields=["is_active", "updated_at"])
                added += was_created
            self.stdout.write(f"{code}: {'created' if created else 'exists'}, {added} permission(s) added.")
        self.stdout.write(self.style.SUCCESS("Roles seeded."))
