# Step 7 — Unit Tests

## Goal

Cover every API endpoint and core business logic with focused, isolated tests using Django's built-in `TestCase` and DRF's `APIClient`.

## Test Layout

```
apps/
├── accounts/tests/test_auth.py     ← signup, login, role enforcement
├── rooms/tests/test_rooms.py       ← CRUD, permission guards
└── bookings/tests/test_bookings.py ← conflict detection, cost calc, cancel
```

## Base Test Mixin

A shared mixin avoids repeating user/room setup in every test class:

```python
# apps/bookings/tests/test_bookings.py (excerpt)
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from datetime import date, timedelta
from decimal import Decimal

from apps.accounts.models import User, Role
from apps.rooms.models import Room, RoomCategory, RoomStatus
from apps.bookings.models import Booking, BookingStatus


class BaseTestCase(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()

        self.guest = User.objects.create_user(
            username="guest1", password="pass1234", role=Role.GUEST
        )
        self.manager = User.objects.create_user(
            username="mgr1", password="pass1234", role=Role.MANAGER, is_staff=True
        )

        category = RoomCategory.objects.create(name="Standard")
        self.room = Room.objects.create(
            category=category,
            room_number="101",
            price_per_night=Decimal("100.00"),
            capacity=2,
            status=RoomStatus.AVAILABLE,
        )
```

## Authentication Tests

```python
# apps/accounts/tests/test_auth.py

class SignupTests(TestCase):
    def test_guest_can_signup(self) -> None:
        resp = self.client.post("/api/auth/signup/", {
            "username": "newuser",
            "password": "strongpass!",
            "email": "new@example.com",
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.get(username="newuser").role, Role.GUEST)

    def test_signup_rejects_short_password(self) -> None:
        resp = self.client.post("/api/auth/signup/", {
            "username": "u", "password": "short",
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_guest_cannot_self_assign_manager_role(self) -> None:
        resp = self.client.post("/api/auth/signup/", {
            "username": "u2", "password": "strongpass!", "role": "manager",
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(username="u", password="pass1234")

    def test_valid_credentials_return_tokens(self) -> None:
        resp = self.client.post("/api/auth/login/", {
            "username": "u", "password": "pass1234",
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)

    def test_wrong_password_is_rejected(self) -> None:
        resp = self.client.post("/api/auth/login/", {
            "username": "u", "password": "wrong",
        })
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
```

## Room Tests

```python
# apps/rooms/tests/test_rooms.py

class RoomPermissionTests(BaseTestCase):
    def test_unauthenticated_can_list_rooms(self) -> None:
        resp = self.client.get("/api/rooms/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_guest_cannot_create_room(self) -> None:
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post("/api/rooms/", {"room_number": "999", ...})
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_can_create_room(self) -> None:
        self.client.force_authenticate(user=self.manager)
        resp = self.client.post("/api/rooms/", {
            "room_number": "200",
            "category": self.room.category.pk,
            "price_per_night": "120.00",
            "capacity": 2,
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
```

## Booking Tests

```python
# apps/bookings/tests/test_bookings.py

class BookingConflictTests(BaseTestCase):
    def _make_booking(self, check_in: str, check_out: str) -> Booking:
        return Booking.objects.create(
            room=self.room,
            guest=self.guest,
            check_in=check_in,
            check_out=check_out,
            guests_count=1,
            status=BookingStatus.CONFIRMED,
        )

    def test_no_conflict_for_non_overlapping_dates(self) -> None:
        self._make_booking("2026-07-01", "2026-07-05")
        conflict = Booking.has_conflict(self.room.pk, date(2026, 7, 6), date(2026, 7, 10))
        self.assertFalse(conflict)

    def test_conflict_detected_for_overlapping_dates(self) -> None:
        self._make_booking("2026-07-01", "2026-07-05")
        conflict = Booking.has_conflict(self.room.pk, date(2026, 7, 3), date(2026, 7, 7))
        self.assertTrue(conflict)

    def test_api_rejects_double_booking(self) -> None:
        self._make_booking("2026-08-01", "2026-08-05")
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post("/api/bookings/", {
            "room": self.room.pk,
            "check_in": "2026-08-03",
            "check_out": "2026-08-07",
            "guests_count": 1,
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class BookingCostTests(BaseTestCase):
    def test_cost_calculated_correctly(self) -> None:
        booking = Booking(
            room=self.room,
            guest=self.guest,
            check_in=date(2026, 9, 1),
            check_out=date(2026, 9, 4),  # 3 nights × £100
            guests_count=1,
            status=BookingStatus.CONFIRMED,
        )
        self.assertEqual(booking.calculate_cost(), Decimal("300.00"))
```

## Running Tests

```bash
# All tests
python manage.py test apps

# Specific app
python manage.py test apps.bookings

# With verbosity
python manage.py test apps --verbosity=2

# In Docker
docker compose exec web python manage.py test apps
```

## Coverage Report

```bash
pip install coverage
coverage run manage.py test apps
coverage report -m
coverage html          # → htmlcov/index.html
```

Target: **≥ 90% coverage** on models, serializers, and views.

## Next Step

[Step 8 — Code Quality Tooling](08-code-quality.md)
