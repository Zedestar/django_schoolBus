from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import RefreshToken, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "phone_number", "is_active", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "phone_number", "first_name", "last_name")
    readonly_fields = ("unique_id", "date_joined", "last_login", "updated_at")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("School bus", {"fields": ("unique_id", "role", "phone_number", "profile_pic", "updated_at")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("School bus", {"fields": ("role", "phone_number", "profile_pic")}),
    )


@admin.register(RefreshToken)
class RefreshTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at", "expires_at", "is_revoked", "ip_address")
    list_filter = ("is_revoked",)
    search_fields = ("user__username", "ip_address")
    readonly_fields = [f.name for f in RefreshToken._meta.fields]

    def has_add_permission(self, request):
        return False
