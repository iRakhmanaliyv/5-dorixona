from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'full_name', 'role', 'phone', 'is_active', 'notify_enabled')
    search_fields = ('username', 'full_name', 'phone')
    list_filter = ('role', 'is_active')

    fieldsets = UserAdmin.fieldsets + (
        ('Qo\'shimcha ma\'lumot', {
            'fields': ('full_name', 'role', 'phone', 'telegram_id', 'notify_enabled')
        }),
    )