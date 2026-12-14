from django.contrib import admin

from .models import StockIn, StockOut, ReminderLog


@admin.register(StockIn)
class StockInAdmin(admin.ModelAdmin):
    list_display = ('partiya', 'miqdor', 'sana', 'hujjat_raqami', 'kim')
    search_fields = ('hujjat_raqami', 'partiya__partiya_raqami')
    list_filter = ('sana',)


@admin.register(StockOut)
class StockOutAdmin(admin.ModelAdmin):
    list_display = ('partiya', 'miqdor', 'sabab', 'narx', 'sana', 'kim', 'manba')
    search_fields = ('partiya__partiya_raqami',)
    list_filter = ('sabab', 'manba', 'sana')


@admin.register(ReminderLog)
class ReminderLogAdmin(admin.ModelAdmin):
    list_display = ('partiya', 'turi', 'sana', 'qolgan_kun', 'qoldiq', 'holat')
    search_fields = ('partiya__partiya_raqami',)
    list_filter = ('turi', 'holat', 'sana')