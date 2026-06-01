from django.contrib import admin

from .models import Amenity, Room, RoomCategory


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "icon")
    search_fields = ("name",)


@admin.register(RoomCategory)
class RoomCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = (
        "room_number",
        "category",
        "floor",
        "price_per_night",
        "capacity",
        "status",
        "amenity_list",
    )
    list_filter = ("status", "category", "floor")
    list_editable = ("status", "price_per_night")
    search_fields = ("room_number", "description")
    filter_horizontal = ("amenities",)
    ordering = ("room_number",)

    @admin.display(description="Amenities")
    def amenity_list(self, obj: Room) -> str:
        return ", ".join(a.name for a in obj.amenities.all()) or "—"
