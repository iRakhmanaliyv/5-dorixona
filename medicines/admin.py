from django.contrib import admin

from .models import Medicine, Batch


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ('name', 'barcode', 'manufacturer', 'unit', 'min_qoldiq', 'retsept_kerak', 'is_active')
    search_fields = ('name', 'barcode', 'manufacturer')
    list_filter = ('unit', 'retsept_kerak', 'is_active')


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ('dori', 'partiya_raqami', 'yaroqlilik_sanasi', 'kirim_narxi', 'sotuv_narxi', 'yetkazuvchi')
    search_fields = ('partiya_raqami', 'dori__name')
    list_filter = ('yaroqlilik_sanasi', 'yetkazuvchi')