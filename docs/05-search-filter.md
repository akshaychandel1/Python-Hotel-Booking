# Step 5 — Search & Filter

## Goal

Let guests search for available rooms by check-in/check-out date, price range, capacity, category, and amenities — all in a single GET request.

## Key File

```
apps/rooms/filters.py   ← RoomFilter
```

## Filter Class

```python
# apps/rooms/filters.py
import django_filters
from django.db.models import QuerySet
from datetime import date

from .models import Room, Amenity, RoomCategory

class RoomFilter(django_filters.FilterSet):
    # Price range
    min_price = django_filters.NumberFilter(field_name="price_per_night", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price_per_night", lookup_expr="lte")

    # Capacity (at-least)
    min_capacity = django_filters.NumberFilter(field_name="capacity", lookup_expr="gte")

    # Amenities — pass multiple: ?amenities=1&amenities=3
    amenities = django_filters.ModelMultipleChoiceFilter(
        queryset=Amenity.objects.all(),
        field_name="amenities",
    )

    # Category by name (case-insensitive)
    category_name = django_filters.CharFilter(
        field_name="category__name", lookup_expr="icontains"
    )

    # Date availability — custom filter
    check_in  = django_filters.DateFilter(method="filter_available")
    check_out = django_filters.DateFilter(method="filter_available")

    class Meta:
        model = Room
        fields = ["status", "floor", "category"]

    def filter_available(self, queryset: QuerySet, name: str, value: date) -> QuerySet:
        # only act when BOTH dates are present
        check_in  = self.data.get("check_in")
        check_out = self.data.get("check_out")
        if not (check_in and check_out):
            return queryset

        from apps.bookings.models import Booking, BookingStatus
        conflicting = Booking.objects.filter(
            status__in=[BookingStatus.PENDING, BookingStatus.CONFIRMED],
            check_in__lt=check_out,
            check_out__gt=check_in,
        ).values_list("room_id", flat=True)

        return queryset.exclude(pk__in=conflicting)
```

## How Date Availability Works

The filter resolves availability at the database layer using a subquery:

1. Find all `room_id` values that have **conflicting** active bookings for the requested window.
2. Exclude those IDs from the room queryset.

This is a single round-trip to the database — no Python-level loops.

## Example Queries

```
# Rooms available 1–5 June under £150/night with WiFi
GET /api/rooms/?check_in=2026-06-01&check_out=2026-06-05&max_price=150&amenities=1

# Deluxe rooms for 3+ guests, ordered by price
GET /api/rooms/?category_name=deluxe&min_capacity=3&ordering=price_per_night

# All available rooms, cheapest first
GET /api/rooms/?status=available&ordering=price_per_night
```

## Wiring into the ViewSet

```python
# apps/rooms/views.py (excerpt)
from rest_framework.filters import OrderingFilter, SearchFilter
from django_filters.rest_framework import DjangoFilterBackend

class RoomViewSet(viewsets.ModelViewSet):
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_class  = RoomFilter
    ordering_fields  = ["price_per_night", "capacity", "floor"]
    search_fields    = ["room_number", "description", "category__name"]
```

`SearchFilter` adds a `?search=` parameter that does a full-text `ILIKE` across the declared fields.

## Response Shape (list)

```json
{
  "count": 12,
  "next": "http://localhost:8000/api/rooms/?page=2",
  "previous": null,
  "results": [
    {
      "id": 3,
      "room_number": "101",
      "category": { "id": 1, "name": "Standard" },
      "amenities": [{ "id": 1, "name": "WiFi" }],
      "price_per_night": "89.00",
      "capacity": 2,
      "status": "available",
      "floor": 1
    }
  ]
}
```

## Next Step

[Step 6 — Django Admin Dashboard](06-admin-dashboard.md)
