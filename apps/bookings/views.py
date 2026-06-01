from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.accounts.permissions import IsManager, IsOwnerOrManager

from .models import Booking, BookingStatus
from .serializers import BookingSerializer, BookingStatusUpdateSerializer


class BookingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = BookingSerializer

    def get_queryset(self):  # type: ignore[override]
        user = self.request.user
        qs = Booking.objects.select_related("room__category", "guest")
        if user.is_manager:  # type: ignore[union-attr]
            return qs.all()
        return qs.filter(guest=user)

    def get_permissions(self) -> list:
        if self.action in ("retrieve", "cancel"):
            return [IsAuthenticated(), IsOwnerOrManager()]
        if self.action == "update_status":
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated()]

    def get_serializer_class(self):  # type: ignore[override]
        if self.action == "update_status":
            return BookingStatusUpdateSerializer
        return BookingSerializer

    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request: Request, pk: int | None = None) -> Response:
        booking = self.get_object()
        if booking.status == BookingStatus.CANCELLED:
            return Response({"detail": "Already cancelled."}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = BookingStatus.CANCELLED
        booking.save(update_fields=["status", "updated_at"])
        return Response(BookingSerializer(booking).data)

    @action(detail=True, methods=["patch"], url_path="status")
    def update_status(self, request: Request, pk: int | None = None) -> Response:
        booking = self.get_object()
        serializer = BookingStatusUpdateSerializer(booking, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(BookingSerializer(booking).data)
