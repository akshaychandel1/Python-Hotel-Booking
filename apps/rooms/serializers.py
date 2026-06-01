from rest_framework import serializers

from .models import Amenity, Room, RoomCategory


class AmenitySerializer(serializers.ModelSerializer[Amenity]):
    class Meta:
        model = Amenity
        fields = ("id", "name", "icon")


class RoomCategorySerializer(serializers.ModelSerializer[RoomCategory]):
    class Meta:
        model = RoomCategory
        fields = ("id", "name", "description")


class RoomReadSerializer(serializers.ModelSerializer[Room]):
    category = RoomCategorySerializer(read_only=True)
    amenities = AmenitySerializer(many=True, read_only=True)

    class Meta:
        model = Room
        fields = (
            "id",
            "room_number",
            "floor",
            "category",
            "amenities",
            "price_per_night",
            "capacity",
            "status",
            "description",
            "image_url",
            "created_at",
            "updated_at",
        )


class RoomWriteSerializer(serializers.ModelSerializer[Room]):
    category = serializers.PrimaryKeyRelatedField(queryset=RoomCategory.objects.all())
    amenities = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Amenity.objects.all(), required=False
    )

    class Meta:
        model = Room
        fields = (
            "id",
            "room_number",
            "floor",
            "category",
            "amenities",
            "price_per_night",
            "capacity",
            "status",
            "description",
            "image_url",
        )
