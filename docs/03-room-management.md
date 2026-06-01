# Step 3 — Room Management

## Goal

Build a dynamic room catalogue with categories, amenities, pricing, and availability. Managers can perform full CRUD; guests can only read.

## Key Files

```
apps/rooms/
├── models.py        ← Amenity, RoomCategory, Room
├── serializers.py   ← nested read / flat write serializers
├── views.py         ← RoomViewSet
├── filters.py       ← RoomFilter (date, price, amenity)
├── admin.py
├── urls.py
└── tests/
    └── test_rooms.py
```

## Data Model

```
Amenity          RoomCategory
  id               id
  name             name
  icon             description

Room
  id
  category  → FK(RoomCategory)
  amenities → M2M(Amenity)
  room_number (unique)
  floor
  price_per_night (Decimal)
  capacity
  status   (available | occupied | maintenance)
  image_url
  description
```

```python
# apps/rooms/models.py (excerpt)
class RoomStatus(models.TextChoices):
    AVAILABLE   = "available",   "Available"
    OCCUPIED    = "occupied",    "Occupied"
    MAINTENANCE = "maintenance", "Under Maintenance"

class Room(models.Model):
    category: models.ForeignKey = models.ForeignKey(
        RoomCategory, on_delete=models.PROTECT, related_name="rooms"
    )
    amenities: models.ManyToManyField = models.ManyToManyField(
        Amenity, blank=True, related_name="rooms"
    )
    room_number: models.CharField = models.CharField(max_length=10, unique=True)
    price_per_night: models.DecimalField = models.DecimalField(
        max_digits=8, decimal_places=2
    )
    capacity: models.PositiveSmallIntegerField = models.PositiveSmallIntegerField(default=2)
    status: models.CharField = models.CharField(
        max_length=15, choices=RoomStatus.choices, default=RoomStatus.AVAILABLE
    )
```

## Why Decimal for Price?

`FloatField` stores approximations (e.g., 99.99 may become 99.98999…). `DecimalField` maps to PostgreSQL `NUMERIC`, which stores exact values — essential for financial calculations.

## Serializers — Read vs Write

We use two serializers for `Room`:

```python
class RoomReadSerializer(serializers.ModelSerializer):
    category = RoomCategorySerializer()         # nested object
    amenities = AmenitySerializer(many=True)    # nested list
    ...

class RoomWriteSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(...)   # accept id
    amenities = serializers.PrimaryKeyRelatedField(many=True, ...)
    ...
```

The read serializer returns rich nested data for display; the write serializer accepts simple IDs to avoid the client having to send full nested objects.

## ViewSet with Permission Split

```python
class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related("category").prefetch_related("amenities")
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = RoomFilter
    ordering_fields = ["price_per_night", "capacity"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), IsManager()]

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return RoomWriteSerializer
        return RoomReadSerializer
```

`select_related` + `prefetch_related` prevents N+1 query problems when listing many rooms.

## API Endpoints

| Method | URL | Auth | Description |
|--------|-----|------|-------------|
| GET | `/api/rooms/` | None | List rooms (filterable) |
| POST | `/api/rooms/` | Manager | Create room |
| GET | `/api/rooms/<id>/` | None | Room detail |
| PUT/PATCH | `/api/rooms/<id>/` | Manager | Update room |
| DELETE | `/api/rooms/<id>/` | Manager | Delete room |
| GET | `/api/amenities/` | None | List amenities |
| GET | `/api/categories/` | None | List categories |

## Next Step

[Step 4 — Booking Engine](04-booking-engine.md)
