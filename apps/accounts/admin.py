from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from apps.core_auth.models import UserRole, UserSecurityState

from .models import User


class UserRoleInline(admin.TabularInline):
    model = UserRole
    fk_name = "user"
    fields = ("role", "is_active", "created_at")
    readonly_fields = ("created_at",)
    extra = 0


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "roles", "phone_number", "is_active", "date_joined")
    list_filter = ("user_roles__role", "is_active", "is_staff")
    search_fields = ("username", "email", "phone_number", "first_name", "last_name")
    readonly_fields = ("unique_id", "date_joined", "last_login", "updated_at")
    inlines = [UserRoleInline]
    actions = ["unlock_accounts"]
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("School bus", {"fields": ("unique_id", "phone_number", "profile_pic", "updated_at")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("School bus", {"fields": ("phone_number", "profile_pic")}),
    )

    @admin.display(description="Roles")
    def roles(self, obj):
        return ", ".join(r.role.code for r in obj.user_roles.all() if r.is_active) or "-"

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("user_roles__role")

    @admin.action(description="Unlock selected accounts")
    def unlock_accounts(self, request, queryset):
        states = UserSecurityState.objects.filter(user__in=queryset, is_locked=True)
        count = 0
        for state in states:
            state.unlock()
            count += 1
        self.message_user(request, f"Unlocked {count} account(s).")
