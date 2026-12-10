from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from apps.core_auth.models import UserRole, UserSecurityState

from .models import DriverProfile, ParentProfile, SchoolAdminProfile, TeacherProfile, User

GENERAL_FIELDS = ("middle_name", "gender", "date_of_birth", "profile_pic", "national_id", "alternative_phone",
                  "address")


class UserRoleInline(admin.TabularInline):
    model = UserRole
    fk_name = "user"
    fields = ("role", "is_active", "created_at")
    readonly_fields = ("created_at",)
    extra = 0


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "is_email_verified", "phone_number", "is_phone_verified", "roles",
                    "is_active", "date_joined")
    list_filter = ("user_roles__role", "is_active", "is_email_verified", "is_phone_verified", "is_staff")
    search_fields = ("username", "email", "phone_number", "first_name", "last_name")
    readonly_fields = ("unique_id", "date_joined", "last_login", "updated_at")
    inlines = [UserRoleInline]  # profile inlines are appended below
    actions = ["unlock_accounts"]
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("School bus", {"fields": ("unique_id", "phone_number", "is_email_verified", "is_phone_verified",
                                   "updated_at")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("School bus", {"fields": ("email", "phone_number")}),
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


#  Profiles ─────────────────────────────────────────────────────────────────

def _profile_admin(model):
    class ProfileAdmin(admin.ModelAdmin):
        list_display = ("user", "gender", "date_of_birth", *model.TYPE_FIELDS[:2], "is_active")
        list_filter = ("is_active", "gender")
        search_fields = ("user__username", "user__first_name", "user__last_name", "national_id")
        readonly_fields = ("unique_id", "created_at", "updated_at", "created_by", "updated_by")
        autocomplete_fields = ("user",)
        fieldsets = (
            (None, {"fields": ("user", "is_active")}),
            ("General information", {"fields": GENERAL_FIELDS}),
            (model.PROFILE_TYPE.replace("_", " ").title(), {"fields": model.TYPE_FIELDS}),
            ("Record", {"fields": ("unique_id", "created_at", "created_by", "updated_at", "updated_by")}),
        )

    ProfileAdmin.__name__ = f"{model.__name__}Admin"
    return ProfileAdmin


def _profile_inline(model):
    return type(f"{model.__name__}Inline", (admin.StackedInline,), {
        "model": model, "fk_name": "user", "extra": 0, "max_num": 1, "can_delete": False,
        "fields": ("is_active", *GENERAL_FIELDS, *model.TYPE_FIELDS),
    })


for _model in (ParentProfile, TeacherProfile, DriverProfile, SchoolAdminProfile):
    admin.site.register(_model, _profile_admin(_model))
    UserAdmin.inlines.append(_profile_inline(_model))
