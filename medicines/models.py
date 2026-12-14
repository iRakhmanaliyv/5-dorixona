from django.core.validators import MinValueValidator
from django.db import models

from accounts.models import User
from suppliers.models import Supplier


class Medicine(models.Model):
    UNIT_CHOICES = (
        ('dona', 'Dona'),
        ('quti', 'Quti'),
        ('ml', 'Ml'),
        ('gr', 'Gr'),
    )

    name = models.CharField(max_length=150, db_index=True)
    barcode = models.CharField(max_length=32, unique=True, db_index=True)
    manufacturer = models.CharField(max_length=120)
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES)
    min_qoldiq = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        validators=[MinValueValidator(0)]
    )
    retsept_kerak = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Batch(models.Model):
    dori = models.ForeignKey(
        Medicine, on_delete=models.PROTECT, related_name='partiyalar'
    )
    partiya_raqami = models.CharField(max_length=40)
    yaroqlilik_sanasi = models.DateField(db_index=True)
    kirim_narxi = models.DecimalField(max_digits=12, decimal_places=2)
    sotuv_narxi = models.DecimalField(max_digits=12, decimal_places=2)
    yetkazuvchi = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, null=True, blank=True
    )
    qabul_sanasi = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ('dori', 'partiya_raqami')
        constraints = [
            models.CheckConstraint(
                condition=models.Q(sotuv_narxi__gte=models.F('kirim_narxi')),
                name='sotuv_narxi_gte_kirim_narxi'
            )
        ]
    def __str__(self):
        return f'{self.dori.name} - {self.partiya_raqami}'
