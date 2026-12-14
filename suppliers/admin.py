from django.contrib import admin

from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'stir', 'is_active', 'created_at')
    search_fields = ('name', 'phone', 'stir')
    list_filter = ('is_active',)