from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    GUEST = "guest", "Guest"
    MANAGER = "manager", "Manager"


class User(AbstractUser):
    role: models.CharField = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.GUEST,
    )

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"

    @property
    def is_manager(self) -> bool:
        return self.role == Role.MANAGER

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"
