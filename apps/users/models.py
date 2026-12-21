from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with unique email and default currency preference."""

    email = models.EmailField(unique=True)
    default_currency = models.CharField(max_length=3, default="USD")

    def __str__(self) -> str:
        return self.email or self.username
