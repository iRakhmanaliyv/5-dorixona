from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Administrator'),
        ('pharmacist', 'Farmatsevt'),
    )

    full_name = models.CharField(max_length=120)
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default='pharmacist')
    phone = models.CharField(max_length=20, blank=True)
    telegram_id = models.BigIntegerField(null=True, blank=True, unique=True)
    notify_enabled = models.BooleanField(default=True)

    def __str__(self):
        return self.username 

