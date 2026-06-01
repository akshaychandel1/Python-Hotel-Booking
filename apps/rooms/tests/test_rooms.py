from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.rooms.models import Amenity, Room, RoomCategory, RoomStatus


def make_category(name: str = "Standard") -> RoomCategory:
    return RoomCategory.objects.get_or_create(name=name)[0]


def make_room(
    room_number: str = "101",
    price: Decimal = Decimal("100.00"),
    room_status: str = RoomStatus.AVAILABLE,
) -> Room:
    return Room.objects.create(
        category=make_category(),
        room_number=room_number,
        price_per_night=price,
        capacity=2,
        status=room_status,
    )


class RoomListTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        make_room("101")
        make_room("102", room_status=RoomStatus.OCCUPIED)

    def test_unauthenticated_can_list_rooms(self) -> None:
        resp = self.client.get("/api/rooms/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 2)

    def test_filter_by_status(self) -> None:
        resp = self.client.get("/api/rooms/?status=available")
        self.assertEqual(resp.data["count"], 1)
        self.assertEqual(resp.data["results"][0]["room_number"], "101")

    def test_filter_by_price_range(self) -> None:
        make_room("103", price=Decimal("200.00"))
        resp = self.client.get("/api/rooms/?max_price=150")
        self.assertEqual(resp.data["count"], 2)

    def test_ordering_by_price(self) -> None:
        make_room("103", price=Decimal("50.00"))
        resp = self.client.get("/api/rooms/?ordering=price_per_night")
        prices = [r["price_per_night"] for r in resp.data["results"]]
        self.assertEqual(prices, sorted(prices))


class RoomPermissionTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.guest = User.objects.create_user(username="guest", password="pass1234", role=Role.GUEST)
        self.manager = User.objects.create_user(
            username="mgr", password="pass1234", role=Role.MANAGER
        )
        self.category = make_category()

    def test_guest_cannot_create_room(self) -> None:
        self.client.force_authenticate(user=self.guest)
        resp = self.client.post(
            "/api/rooms/",
            {"room_number": "999", "category": self.category.pk, "price_per_night": "100"},
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_can_create_room(self) -> None:
        self.client.force_authenticate(user=self.manager)
        resp = self.client.post(
            "/api/rooms/",
            {
                "room_number": "200",
                "category": self.category.pk,
                "price_per_night": "120.00",
                "capacity": 2,
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["room_number"], "200")

    def test_unauthenticated_cannot_create_room(self) -> None:
        resp = self.client.post("/api/rooms/", {"room_number": "300"})
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_manager_can_update_room(self) -> None:
        room = make_room("111")
        self.client.force_authenticate(user=self.manager)
        resp = self.client.patch(f"/api/rooms/{room.pk}/", {"price_per_night": "150.00"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_manager_can_delete_room(self) -> None:
        room = make_room("112")
        self.client.force_authenticate(user=self.manager)
        resp = self.client.delete(f"/api/rooms/{room.pk}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)


class RoomAmenityTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.manager = User.objects.create_user(
            username="mgr", password="pass1234", role=Role.MANAGER
        )
        self.wifi = Amenity.objects.create(name="WiFi")
        self.pool = Amenity.objects.create(name="Pool")
        self.category = make_category()

    def test_manager_can_assign_amenities(self) -> None:
        self.client.force_authenticate(user=self.manager)
        resp = self.client.post(
            "/api/rooms/",
            {
                "room_number": "301",
                "category": self.category.pk,
                "price_per_night": "200.00",
                "capacity": 4,
                "amenities": [self.wifi.pk, self.pool.pk],
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        room = Room.objects.get(room_number="301")
        self.assertEqual(room.amenities.count(), 2)
