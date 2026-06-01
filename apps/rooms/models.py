from django.db import models


class Amenity(models.Model):
    name: models.CharField = models.CharField(max_length=50, unique=True)
    icon: models.CharField = models.CharField(max_length=50, blank=True)

    class Meta:
        verbose_name_plural = "amenities"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class RoomCategory(models.Model):
    name: models.CharField = models.CharField(max_length=50, unique=True)
    description: models.TextField = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "room categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class RoomStatus(models.TextChoices):
    AVAILABLE = "available", "Available"
    OCCUPIED = "occupied", "Occupied"
    MAINTENANCE = "maintenance", "Under Maintenance"


class Room(models.Model):
    category: models.ForeignKey = models.ForeignKey(
        RoomCategory, on_delete=models.PROTECT, related_name="rooms"
    )
    amenities: models.ManyToManyField = models.ManyToManyField(
        Amenity, blank=True, related_name="rooms"
    )
    room_number: models.CharField = models.CharField(max_length=10, unique=True)
    floor: models.PositiveSmallIntegerField = models.PositiveSmallIntegerField(default=1)
    price_per_night: models.DecimalField = models.DecimalField(
        max_digits=8, decimal_places=2
    )
    capacity: models.PositiveSmallIntegerField = models.PositiveSmallIntegerField(default=2)
    status: models.CharField = models.CharField(
        max_length=15, choices=RoomStatus.choices, default=RoomStatus.AVAILABLE
    )
    description: models.TextField = models.TextField(blank=True)
    image_url: models.URLField = models.URLField(blank=True)
    created_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    updated_at: models.DateTimeField = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["room_number"]

    def __str__(self) -> str:
        return f"Room {self.room_number} ({self.category})"
