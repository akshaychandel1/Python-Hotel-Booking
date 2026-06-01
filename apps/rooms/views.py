from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from apps.accounts.permissions import IsManager

from .filters import RoomFilter
from .models import Amenity, Room, RoomCategory
from .serializers import (
    AmenitySerializer,
    RoomCategorySerializer,
    RoomReadSerializer,
    RoomWriteSerializer,
)


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related("category").prefetch_related("amenities")
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_class = RoomFilter
    ordering_fields = ["price_per_night", "capacity", "floor", "room_number"]
    ordering = ["room_number"]
    search_fields = ["room_number", "description", "category__name"]

    def get_permissions(self) -> list:
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), IsManager()]

    def get_serializer_class(self):  # type: ignore[override]
        if self.action in ("create", "update", "partial_update"):
            return RoomWriteSerializer
        return RoomReadSerializer


class RoomCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RoomCategory.objects.all()
    serializer_class = RoomCategorySerializer
    permission_classes = [AllowAny]


class AmenityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Amenity.objects.all()
    serializer_class = AmenitySerializer
    permission_classes = [AllowAny]
