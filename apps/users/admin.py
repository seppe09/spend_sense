from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "default_currency", "is_staff", "is_active")
    list_filter = ("default_currency", "is_staff", "is_superuser", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Preferences", {"fields": ("default_currency",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Preferences", {"fields": ("email", "default_currency")}),
    )
