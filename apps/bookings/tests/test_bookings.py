from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.bookings.models import Booking, BookingStatus
from apps.rooms.models import Room, RoomCategory, RoomStatus


def make_room(room_number: str = "101", price: Decimal = Decimal("100.00")) -> Room:
    category = RoomCategory.objects.get_or_create(name="Standard")[0]
    return Room.objects.create(
        category=category,
        room_number=room_number,
        price_per_night=price,
        capacity=2,
        status=RoomStatus.AVAILABLE,
    )


class BaseBookingTestCase(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.guest = User.objects.create_user(
            username="guest1", password="pass1234", role=Role.GUEST
        )
        self.manager = User.objects.create_user(
            username="mgr1", password="pass1234", role=Role.MANAGER
        )
        self.room = make_room()

    def _create_confirmed_booking(
        self, check_in: str, check_out: str, room: Room | None = None
    ) -> Booking:
        return Booking.objects.create(
            room=room or self.room,
            guest=self.guest,
            check_in=check_in,
            check_out=check_out,
            guests_count=1,
            status=BookingStatus.CONFIRMED,
        )


class BookingConflictTests(BaseBookingTestCase):
    def test_no_conflict_for_adjacent_dates(self) -> None:
        self._create_confirmed_booking("2026-07-01", "2026-07-05")
        conflict = Booking.has_conflict(self.room.pk, date(2026, 7, 5), date(2026, 7, 10))
        self.assertFalse(conflict)

    def test_no_conflict_for_completely_different_dates(self) -> None:
        self._create_confirmed_booking("2026-07-01", "2026-07-05")
        conflict = Booking.has_conflict(self.room.pk, date(2026, 7, 6), date(2026, 7, 10))
        self.assertFalse(conflict)

    def test_conflict_detected_for_overlapping_start(self) -> None:
        self._create_confirmed_booking("2026-07-01", "2026-07-05")
        conflict = Booking.has_conflict(self.room.pk, date(2026, 7, 3), date(2026, 7, 7))
        self.assertTrue(conflict)

    def test_conflict_detected_for_contained_booking(self) -> None:
        self._create_confirmed_booking("2026-07-01", "2026-07-10")
        conflict = Booking.has_conflict(self.room.pk, date(2026, 7, 3), date(2026, 7, 5))
        self.assertTrue(conflict)

    def test_cancelled_booking_does_not_block_dates(self) -> None:
        Booking.objects.create(
            room=self.room,
            guest=self.guest,
            check_in="2026-07-01",
            check_out="2026-07-05",
            guests_count=1,
            status=BookingStatus.CANCELLED,
        )
        conflict = Booking.has_conflict(self.room.pk, date(2026, 7, 1), date(2026, 7, 5))
        self.assertFalse(conflict)

    def test_api_rejects_double_booking(self) -> None:
        self._create_confirmed_booking("2026-08-01", "2026-08-05")
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post(
            "/api/bookings/",
            {
                "room": self.room.pk,
                "check_in": "2026-08-03",
                "check_out": "2026-08-07",
                "guests_count": 1,
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class BookingCostTests(BaseBookingTestCase):
    def test_cost_calculated_for_single_night(self) -> None:
        booking = Booking(
            room=self.room,
            guest=self.guest,
            check_in=date(2026, 9, 1),
            check_out=date(2026, 9, 2),
            guests_count=1,
            status=BookingStatus.CONFIRMED,
        )
        self.assertEqual(booking.calculate_cost(), Decimal("100.00"))

    def test_cost_calculated_for_multiple_nights(self) -> None:
        booking = Booking(
            room=self.room,
            guest=self.guest,
            check_in=date(2026, 9, 1),
            check_out=date(2026, 9, 4),
            guests_count=1,
            status=BookingStatus.CONFIRMED,
        )
        self.assertEqual(booking.calculate_cost(), Decimal("300.00"))

    def test_cost_stored_on_save(self) -> None:
        self.client.force_authenticate(user=self.guest)
        tomorrow = date.today() + timedelta(days=1)
        day_after = tomorrow + timedelta(days=3)
        resp = self.client.post(
            "/api/bookings/",
            {
                "room": self.room.pk,
                "check_in": str(tomorrow),
                "check_out": str(day_after),
                "guests_count": 1,
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(resp.data["total_cost"]), Decimal("300.00"))


class BookingValidationTests(BaseBookingTestCase):
    def test_check_out_must_be_after_check_in(self) -> None:
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post(
            "/api/bookings/",
            {
                "room": self.room.pk,
                "check_in": "2026-09-05",
                "check_out": "2026-09-01",
                "guests_count": 1,
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_check_in_cannot_be_past(self) -> None:
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post(
            "/api/bookings/",
            {
                "room": self.room.pk,
                "check_in": "2020-01-01",
                "check_out": "2020-01-05",
                "guests_count": 1,
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unavailable_room_cannot_be_booked(self) -> None:
        self.room.status = RoomStatus.MAINTENANCE
        self.room.save()
        self.client.force_authenticate(user=self.guest)
        tomorrow = date.today() + timedelta(days=1)
        resp = self.client.post(
            "/api/bookings/",
            {
                "room": self.room.pk,
                "check_in": str(tomorrow),
                "check_out": str(tomorrow + timedelta(days=2)),
                "guests_count": 1,
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class BookingCancelTests(BaseBookingTestCase):
    def test_guest_can_cancel_own_booking(self) -> None:
        tomorrow = date.today() + timedelta(days=1)
        booking = self._create_confirmed_booking(
            str(tomorrow), str(tomorrow + timedelta(days=2))
        )
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post(f"/api/bookings/{booking.pk}/cancel/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingStatus.CANCELLED)

    def test_cannot_cancel_already_cancelled_booking(self) -> None:
        tomorrow = date.today() + timedelta(days=1)
        booking = Booking.objects.create(
            room=self.room,
            guest=self.guest,
            check_in=tomorrow,
            check_out=tomorrow + timedelta(days=2),
            guests_count=1,
            status=BookingStatus.CANCELLED,
        )
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post(f"/api/bookings/{booking.pk}/cancel/")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class BookingScopeTests(BaseBookingTestCase):
    def test_guest_only_sees_own_bookings(self) -> None:
        other_guest = User.objects.create_user(username="other", password="pass1234")
        tomorrow = date.today() + timedelta(days=1)
        room2 = make_room("102")
        self._create_confirmed_booking(str(tomorrow), str(tomorrow + timedelta(days=1)))
        Booking.objects.create(
            room=room2,
            guest=other_guest,
            check_in=tomorrow,
            check_out=tomorrow + timedelta(days=1),
            guests_count=1,
            status=BookingStatus.CONFIRMED,
        )
        self.client.force_authenticate(user=self.guest)
        resp = self.client.get("/api/bookings/")
        self.assertEqual(resp.data["count"], 1)

    def test_manager_sees_all_bookings(self) -> None:
        other_guest = User.objects.create_user(username="other2", password="pass1234")
        tomorrow = date.today() + timedelta(days=1)
        room2 = make_room("103")
        self._create_confirmed_booking(str(tomorrow), str(tomorrow + timedelta(days=1)))
        Booking.objects.create(
            room=room2,
            guest=other_guest,
            check_in=tomorrow,
            check_out=tomorrow + timedelta(days=1),
            guests_count=1,
            status=BookingStatus.CONFIRMED,
        )
        self.client.force_authenticate(user=self.manager)
        resp = self.client.get("/api/bookings/")
        self.assertEqual(resp.data["count"], 2)
