from datetime import date

import django_filters
from django.db.models import QuerySet

from .models import Amenity, Room


class RoomFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name="price_per_night", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price_per_night", lookup_expr="lte")
    min_capacity = django_filters.NumberFilter(field_name="capacity", lookup_expr="gte")
    category_name = django_filters.CharFilter(
        field_name="category__name", lookup_expr="icontains"
    )
    amenities = django_filters.ModelMultipleChoiceFilter(
        queryset=Amenity.objects.all(),
        field_name="amenities",
        conjoined=True,
    )
    check_in = django_filters.DateFilter(method="filter_by_availability")
    check_out = django_filters.DateFilter(method="filter_by_availability")

    class Meta:
        model = Room
        fields = ["status", "floor", "category"]

    def filter_by_availability(
        self, queryset: QuerySet[Room], name: str, value: date
    ) -> QuerySet[Room]:
        check_in_raw = self.data.get("check_in")
        check_out_raw = self.data.get("check_out")

        if not (check_in_raw and check_out_raw):
            return queryset

        from apps.bookings.models import Booking, BookingStatus

        conflicting_ids = Booking.objects.filter(
            status__in=[BookingStatus.PENDING, BookingStatus.CONFIRMED],
            check_in__lt=check_out_raw,
            check_out__gt=check_in_raw,
        ).values_list("room_id", flat=True)

        return queryset.exclude(pk__in=conflicting_ids)
