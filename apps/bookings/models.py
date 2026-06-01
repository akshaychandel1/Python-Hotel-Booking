from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db import models


class BookingStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    CONFIRMED = "confirmed", "Confirmed"
    CANCELLED = "cancelled", "Cancelled"


class Booking(models.Model):
    room: models.ForeignKey = models.ForeignKey(
        "rooms.Room", on_delete=models.PROTECT, related_name="bookings"
    )
    guest: models.ForeignKey = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings"
    )
    check_in: models.DateField = models.DateField()
    check_out: models.DateField = models.DateField()
    guests_count: models.PositiveSmallIntegerField = models.PositiveSmallIntegerField(default=1)
    status: models.CharField = models.CharField(
        max_length=10, choices=BookingStatus.choices, default=BookingStatus.PENDING
    )
    total_cost: models.DecimalField = models.DecimalField(
        max_digits=10, decimal_places=2, editable=False, default=Decimal("0.00")
    )
    created_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    updated_at: models.DateTimeField = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Booking #{self.pk} — Room {self.room.room_number} by {self.guest.username}"

    def calculate_cost(self) -> Decimal:
        nights = (self.check_out - self.check_in).days
        return Decimal(nights) * self.room.price_per_night

    def save(self, *args: object, **kwargs: object) -> None:
        self.total_cost = self.calculate_cost()
        super().save(*args, **kwargs)

    @staticmethod
    def has_conflict(
        room_id: int,
        check_in: date,
        check_out: date,
        exclude_id: int | None = None,
    ) -> bool:
        qs = Booking.objects.filter(
            room_id=room_id,
            status__in=[BookingStatus.PENDING, BookingStatus.CONFIRMED],
            check_in__lt=check_out,
            check_out__gt=check_in,
        )
        if exclude_id is not None:
            qs = qs.exclude(pk=exclude_id)
        return qs.exists()
