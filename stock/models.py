from django.core.validators import MinValueValidator
from django.db import models

from accounts.models import User
from medicines.models import Batch


class StockIn(models.Model):
    partiya = models.ForeignKey(
        Batch, on_delete=models.PROTECT, related_name='kirimlar'
    )
    miqdor = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    sana = models.DateField()
    hujjat_raqami = models.CharField(max_length=40, blank=True)
    izoh = models.TextField(blank=True)
    kim = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(miqdor__gt=0),
                name='stockin_miqdor_gt_0'
            )
        ]

    def __str__(self):
        return f'Kirim: {self.partiya} - {self.miqdor}'


class StockOut(models.Model):
    SABAB_CHOICES = (
        ('sotuv', 'Sotuv'),
        ('qaytarish', 'Qaytarish'),
        ('yaroqsiz', 'Yaroqsiz'),
    )
    MANBA_CHOICES = (
        ('api', 'API'),
        ('bot', 'Bot'),
    )

    partiya = models.ForeignKey(
        Batch, on_delete=models.PROTECT, related_name='chiqimlar'
    )
    miqdor = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    sabab = models.CharField(max_length=12, choices=SABAB_CHOICES)
    narx = models.DecimalField(max_digits=12, decimal_places=2)
    sana = models.DateField()
    izoh = models.TextField(blank=True)
    kim = models.ForeignKey(User, on_delete=models.PROTECT)
    manba = models.CharField(max_length=10, choices=MANBA_CHOICES, default='api')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(miqdor__gt=0),
                name='stockout_miqdor_gt_0'
            )
        ]

    def __str__(self):
        return f'Chiqim: {self.partiya} - {self.miqdor}'


class ReminderLog(models.Model):
    TURI_CHOICES = (
        ('muddat', 'Muddat'),
        ('min_qoldiq', 'Min qoldiq'),
    )
    HOLAT_CHOICES = (
        ('yuborildi', 'Yuborildi'),
        ('xato', 'Xato'),
    )

    partiya = models.ForeignKey(
        Batch, on_delete=models.CASCADE, related_name='eslatmalar'
    )
    turi = models.CharField(max_length=16, choices=TURI_CHOICES)
    sana = models.DateField(db_index=True)
    qolgan_kun = models.IntegerField()
    qoldiq = models.DecimalField(max_digits=10, decimal_places=2)
    chat_id = models.BigIntegerField()
    holat = models.CharField(max_length=10, choices=HOLAT_CHOICES)
    xato_matni = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('partiya', 'turi', 'sana', 'chat_id')

    def __str__(self):
        return f'{self.partiya} - {self.turi} - {self.sana}'