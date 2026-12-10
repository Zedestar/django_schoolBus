from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import RefreshToken, User, UserLoginAudit, UserSecurityState


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "phone_number", "is_active", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "phone_number", "first_name", "last_name")
    readonly_fields = ("unique_id", "date_joined", "last_login", "updated_at")
    actions = ["unlock_accounts"]
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("School bus", {"fields": ("unique_id", "role", "phone_number", "profile_pic", "updated_at")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("School bus", {"fields": ("role", "phone_number", "profile_pic")}),
    )

    @admin.action(description="Unlock selected accounts")
    def unlock_accounts(self, request, queryset):
        states = UserSecurityState.objects.filter(user__in=queryset, is_locked=True)
        count = 0
        for state in states:
            state.unlock()
            count += 1
        self.message_user(request, f"Unlocked {count} account(s).")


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
