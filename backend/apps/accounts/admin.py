from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AccountClaimRequest, OTPChallenge, User, UserRole


class UserRoleInline(admin.TabularInline):
    model = UserRole
    extra = 0


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    inlines = [UserRoleInline]
    list_display = ("username", "email", "p_no", "is_active_account", "is_staff")
    fieldsets = UserAdmin.fieldsets + (
        ("UNI-MASS", {"fields": ("p_no", "phone", "totp_enabled", "is_active_account")}),
    )


admin.site.register(AccountClaimRequest)
admin.site.register(OTPChallenge)
