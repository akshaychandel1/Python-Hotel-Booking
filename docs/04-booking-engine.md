# Step 4 — Booking Engine

## Goal

Handle reservations with conflict detection (no double-bookings), automatic cost calculation, and clean lifecycle management (pending → confirmed → cancelled).

## Key Files

```
apps/bookings/
├── models.py        ← Booking model + conflict check
├── serializers.py   ← BookingSerializer with validation
├── views.py         ← BookingViewSet
├── urls.py
└── tests/
    └── test_bookings.py
```

## Data Model

```
Booking
  id
  room        → FK(Room)
  guest       → FK(User)
  check_in    Date
  check_out   Date
  guests_count
  status      (pending | confirmed | cancelled)
  total_cost  Decimal  ← computed on save
  created_at  DateTime
  updated_at  DateTime
```

```python
# apps/bookings/models.py (excerpt)
class BookingStatus(models.TextChoices):
    PENDING   = "pending",   "Pending"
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
        max_digits=10, decimal_places=2, editable=False
    )
```

## Double-Booking Prevention

A booking conflicts when the requested date range overlaps any **active** existing booking for the same room:

```
existing:  [check_in -------- check_out)
new:              [check_in -------- check_out)
```

Overlap exists when `new.check_in < existing.check_out AND new.check_out > existing.check_in`.

```python
# apps/bookings/models.py
@staticmethod
def has_conflict(room_id: int, check_in: date, check_out: date, exclude_id: int | None = None) -> bool:
    qs = Booking.objects.filter(
        room_id=room_id,
        status__in=[BookingStatus.PENDING, BookingStatus.CONFIRMED],
        check_in__lt=check_out,
        check_out__gt=check_in,
    )
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return qs.exists()
```

This runs as a single database query and uses Django's ORM conditions to express the interval overlap precisely.

## Cost Calculation

```python
def calculate_cost(self) -> Decimal:
    nights = (self.check_out - self.check_in).days
    return Decimal(nights) * self.room.price_per_night

def save(self, *args, **kwargs) -> None:
    self.total_cost = self.calculate_cost()
    super().save(*args, **kwargs)
```

Cost is recomputed automatically on every save so it stays in sync if the room price or dates change.

## Serializer Validation

```python
# apps/bookings/serializers.py (excerpt)
class BookingSerializer(serializers.ModelSerializer):

    def validate(self, data: dict) -> dict:
        check_in: date = data["check_in"]
        check_out: date = data["check_out"]

        if check_in >= check_out:
            raise serializers.ValidationError("check_out must be after check_in.")

        if check_in < date.today():
            raise serializers.ValidationError("check_in cannot be in the past.")

        room: Room = data["room"]
        if room.status != RoomStatus.AVAILABLE:
            raise serializers.ValidationError(f"Room {room.room_number} is not available.")

        booking_id = self.instance.pk if self.instance else None
        if Booking.has_conflict(room.pk, check_in, check_out, exclude_id=booking_id):
            raise serializers.ValidationError(
                "Room is already booked for the selected dates."
            )
        return data
```

## View — Scoped Queryset

Guests only see their own bookings; managers see all:

```python
def get_queryset(self) -> QuerySet:
    user = self.request.user
    if user.is_manager:
        return Booking.objects.select_related("room", "guest").all()
    return Booking.objects.select_related("room").filter(guest=user)
```

## Cancellation

```python
@action(detail=True, methods=["post"])
def cancel(self, request: Request, pk: int | None = None) -> Response:
    booking = self.get_object()
    if booking.status == BookingStatus.CANCELLED:
        return Response({"detail": "Already cancelled."}, status=400)
    booking.status = BookingStatus.CANCELLED
    booking.save(update_fields=["status"])
    return Response(BookingSerializer(booking).data)
```

## API Endpoints

| Method | URL | Auth | Description |
|--------|-----|------|-------------|
| GET | `/api/bookings/` | Authenticated | List my bookings |
| POST | `/api/bookings/` | Authenticated | Create booking |
| GET | `/api/bookings/<id>/` | Owner/Manager | Booking detail |
| PATCH | `/api/bookings/<id>/` | Manager | Update status |
| POST | `/api/bookings/<id>/cancel/` | Owner/Manager | Cancel booking |

## Next Step

[Step 5 — Search & Filter](05-search-filter.md)
