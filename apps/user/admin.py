from django.contrib import admin
from .models import CustomUser
from django.contrib.auth.admin import UserAdmin

from .models import SupplierProfile


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    ordering = ("phone",)
    list_display = ("phone", "first_name", "is_approved", "is_staff")
    search_fields = ("phone", "first_name")
    fieldsets = (
        (None, {"fields": ("phone", "password", "first_name", "is_approved")}),
        ("Права", {"fields": ("is_active", "is_staff", "is_superuser")}),
    )
    add_fieldsets = ((None, {"fields": ("phone", "password1", "password2")}),)


admin.site.register(SupplierProfile)