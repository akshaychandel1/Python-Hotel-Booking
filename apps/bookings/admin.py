from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils.html import format_html

from .models import Booking, BookingStatus


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "room_number",
        "guest_name",
        "check_in",
        "check_out",
        "nights",
        "total_cost",
        "colored_status",
        "created_at",
    )
    list_filter = ("status", "check_in", "room__category")
    search_fields = ("room__room_number", "guest__username", "guest__email")
    ordering = ("-created_at",)
    readonly_fields = ("total_cost", "created_at", "updated_at")
    date_hierarchy = "check_in"
    actions = ["confirm_bookings", "cancel_bookings"]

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
            BookingStatus.PENDING: "orange",
            BookingStatus.CONFIRMED: "green",
            BookingStatus.CANCELLED: "red",
        }
        colour = colours.get(obj.status, "grey")
        return format_html('<b style="color:{}">{}</b>', colour, obj.get_status_display())

    @admin.action(description="Confirm selected bookings")
    def confirm_bookings(self, request: HttpRequest, queryset: QuerySet[Booking]) -> None:
        updated = queryset.filter(status=BookingStatus.PENDING).update(
            status=BookingStatus.CONFIRMED
        )
        self.message_user(request, f"{updated} booking(s) confirmed.")

    @admin.action(description="Cancel selected bookings")
    def cancel_bookings(self, request: HttpRequest, queryset: QuerySet[Booking]) -> None:
        updated = queryset.exclude(status=BookingStatus.CANCELLED).update(
            status=BookingStatus.CANCELLED
        )
        self.message_user(request, f"{updated} booking(s) cancelled.")
