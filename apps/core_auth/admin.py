from django.contrib import admin

from .models import (
    Permission, PermissionGroup, RefreshToken, Role, RolePermission, UserLoginAudit, UserRole, UserSecurityState,
)


#  Roles & Permissions ──────────────────────────────────────────────────────

@admin.register(PermissionGroup)
class PermissionGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "is_active")
    search_fields = ("name",)


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "group", "is_active")
    list_filter = ("group", "is_active")
    search_fields = ("code", "name")
    readonly_fields = ("unique_id", "code", "created_at", "updated_at")  # codes come from the seed


class RolePermissionInline(admin.TabularInline):
    model = RolePermission
    fields = ("permission", "is_active")
    autocomplete_fields = ("permission",)
    extra = 0


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_system", "allow_self_registration", "is_active")
    list_filter = ("is_system", "is_active")
    search_fields = ("code", "name")
    readonly_fields = ("unique_id", "created_at", "updated_at")
    inlines = [RolePermissionInline]

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj and obj.is_system:
            fields += ["code", "is_system"]  # the code refers to system roles by code
        return fields

    def has_delete_permission(self, request, obj=None):
        return not (obj and obj.is_system) and super().has_delete_permission(request, obj)


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ("role", "permission", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("role__code", "permission__code")


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "is_active", "created_at")
    list_filter = ("role", "is_active")
    search_fields = ("user__username", "role__code")
    autocomplete_fields = ("user",)


#  Sessions & Login Security ────────────────────────────────────────────────

@admin.register(RefreshToken)
class RefreshTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at", "expires_at", "is_revoked", "ip_address")
    list_filter = ("is_revoked",)
    search_fields = ("user__username", "ip_address")
    readonly_fields = [f.name for f in RefreshToken._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(UserSecurityState)
class UserSecurityStateAdmin(admin.ModelAdmin):
    list_display = ("user", "failed_attempts", "is_locked", "locked_until", "last_login_ip", "updated_at")
    list_filter = ("is_locked",)
    search_fields = ("user__username",)
    readonly_fields = [f.name for f in UserSecurityState._meta.fields]
    actions = ["unlock"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Unlock selected accounts")
    def unlock(self, request, queryset):
        for state in queryset:
            state.unlock()
        self.message_user(request, f"Unlocked {queryset.count()} account(s).")


@admin.register(UserLoginAudit)
class UserLoginAuditAdmin(admin.ModelAdmin):
    list_display = ("username", "status", "ip_address", "created_at")
    list_filter = ("status",)
    search_fields = ("username", "ip_address")
    readonly_fields = [f.name for f in UserLoginAudit._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
