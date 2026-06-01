# Step 6 — Django Admin Dashboard

## Goal

Give staff a rich interface to manage rooms, bookings, and users — with custom list views, filters, actions, and an occupancy summary.

## Key File

```
apps/bookings/admin.py
apps/rooms/admin.py
apps/accounts/admin.py
```

## Booking Admin

```python
# apps/bookings/admin.py
from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils.html import format_html

from .models import Booking, BookingStatus

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display   = ("id", "room_number", "guest_name", "check_in", "check_out",
                      "nights", "total_cost", "colored_status", "created_at")
    list_filter    = ("status", "check_in", "room__category")
    search_fields  = ("room__room_number", "guest__username", "guest__email")
    ordering       = ("-created_at",)
    readonly_fields = ("total_cost", "created_at", "updated_at")
    date_hierarchy  = "check_in"

    # Custom computed columns
    @admin.display(description="Room")
    def room_number(self, obj: Booking) -> str:
        return obj.room.room_number

    @admin.display(description="Guest")
    def guest_name(self, obj: Booking) -> str:
        return obj.guest.get_full_name() or obj.guest.username

    @admin.display(description="Nights")
    def nights(self, obj: Booking) -> int:
        return (obj.check_out - obj.check_in).days

    @admin.display(description="Status")
    def colored_status(self, obj: Booking) -> str:
        colours = {
            BookingStatus.PENDING:   "orange",
            BookingStatus.CONFIRMED: "green",
            BookingStatus.CANCELLED: "red",
        }
        colour = colours.get(obj.status, "grey")
        return format_html('<b style="color:{}">{}</b>', colour, obj.get_status_display())

    # Bulk action: confirm selected
    @admin.action(description="Confirm selected bookings")
    def confirm_bookings(self, request: HttpRequest, queryset: QuerySet) -> None:
        updated = queryset.filter(status=BookingStatus.PENDING).update(
            status=BookingStatus.CONFIRMED
        )
        self.message_user(request, f"{updated} booking(s) confirmed.")

    actions = ["confirm_bookings"]
```

## Room Admin

```python
# apps/rooms/admin.py
@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display  = ("room_number", "category", "floor", "price_per_night",
                     "capacity", "status", "amenity_list")
    list_filter   = ("status", "category", "floor")
    list_editable = ("status", "price_per_night")   # inline editing in list view
    search_fields = ("room_number", "description")
    filter_horizontal = ("amenities",)               # cleaner M2M widget

    @admin.display(description="Amenities")
    def amenity_list(self, obj: Room) -> str:
        return ", ".join(a.name for a in obj.amenities.all()) or "—"
```

`list_editable` lets managers update room status directly from the list page without opening each row.

## Occupancy Summary — Custom Admin View

Register a custom URL on the admin site to show a simple occupancy report:

```python
# hotel/admin_site.py
from django.contrib.admin import AdminSite
from django.http import HttpRequest, HttpResponse
from django.template.response import TemplateResponse

class HotelAdminSite(AdminSite):
    site_header = "Hotel Management"
    index_title = "Dashboard"

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom = [path("occupancy/", self.admin_view(self.occupancy_view), name="occupancy")]
        return custom + urls

    def occupancy_view(self, request: HttpRequest) -> HttpResponse:
        from apps.rooms.models import Room, RoomStatus
        from apps.bookings.models import Booking, BookingStatus
        from datetime import date

        today = date.today()
        context = {
            **self.each_context(request),
            "total_rooms":     Room.objects.count(),
            "occupied_today":  Booking.objects.filter(
                status=BookingStatus.CONFIRMED,
                check_in__lte=today,
                check_out__gt=today,
            ).count(),
            "pending_today":   Booking.objects.filter(
                status=BookingStatus.PENDING,
                check_in=today,
            ).count(),
        }
        return TemplateResponse(request, "admin/occupancy.html", context)
```

## Admin URLs Registered

| URL | Description |
|-----|-------------|
| `/admin/` | Default Django admin index |
| `/admin/bookings/booking/` | Booking list & detail |
| `/admin/rooms/room/` | Room list with inline edit |
| `/admin/accounts/user/` | User management |
| `/admin/occupancy/` | Occupancy report |

## Next Step

[Step 7 — Unit Tests](07-unit-tests.md)
