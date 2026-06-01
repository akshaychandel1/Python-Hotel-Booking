from datetime import date
from typing import Any

from rest_framework import serializers

from apps.rooms.models import Room, RoomStatus
from apps.rooms.serializers import RoomReadSerializer

from .models import Booking, BookingStatus


class BookingSerializer(serializers.ModelSerializer[Booking]):
    room_detail = RoomReadSerializer(source="room", read_only=True)
    guest_username = serializers.CharField(source="guest.username", read_only=True)

    class Meta:
        model = Booking
        fields = (
            "id",
            "room",
            "room_detail",
            "guest",
            "guest_username",
            "check_in",
            "check_out",
            "guests_count",
            "status",
            "total_cost",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "guest", "total_cost", "created_at", "updated_at", "status")

    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        check_in: date = data.get("check_in", getattr(self.instance, "check_in", None))
        check_out: date = data.get("check_out", getattr(self.instance, "check_out", None))
        room: Room = data.get("room", getattr(self.instance, "room", None))

        if check_in >= check_out:
            raise serializers.ValidationError({"check_out": "check_out must be after check_in."})

        if check_in < date.today():
            raise serializers.ValidationError({"check_in": "check_in cannot be in the past."})

        if room.status != RoomStatus.AVAILABLE:
            raise serializers.ValidationError(
                {"room": f"Room {room.room_number} is not available."}
            )

        exclude_id = self.instance.pk if self.instance else None
        if Booking.has_conflict(room.pk, check_in, check_out, exclude_id=exclude_id):
            raise serializers.ValidationError(
                {"non_field_errors": "Room is already booked for the selected dates."}
            )

        return data

    def create(self, validated_data: dict[str, Any]) -> Booking:
        validated_data["guest"] = self.context["request"].user
        return super().create(validated_data)


class BookingStatusUpdateSerializer(serializers.ModelSerializer[Booking]):
    class Meta:
        model = Booking
        fields = ("status",)

    def validate_status(self, value: str) -> str:
        if self.instance and self.instance.status == BookingStatus.CANCELLED:
            raise serializers.ValidationError("Cannot change status of a cancelled booking.")
        return value
