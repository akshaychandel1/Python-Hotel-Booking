from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User


class SignupTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.url = "/api/auth/signup/"

    def test_guest_can_signup(self) -> None:
        resp = self.client.post(
            self.url,
            {"username": "alice", "password": "strongpass!", "email": "alice@example.com"},
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="alice")
        self.assertEqual(user.role, Role.GUEST)

    def test_signup_requires_minimum_password_length(self) -> None:
        resp = self.client.post(self.url, {"username": "bob", "password": "short"})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", resp.data)

    def test_guest_cannot_self_assign_manager_role(self) -> None:
        resp = self.client.post(
            self.url,
            {"username": "hacker", "password": "strongpass!", "role": "manager"},
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_manager_can_create_manager_account(self) -> None:
        manager = User.objects.create_user(
            username="mgr", password="pass1234", role=Role.MANAGER
        )
        self.client.force_authenticate(user=manager)
        resp = self.client.post(
            self.url,
            {"username": "newmgr", "password": "strongpass!", "role": "manager"},
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.get(username="newmgr").role, Role.MANAGER)

    def test_duplicate_username_rejected(self) -> None:
        User.objects.create_user(username="existing", password="pass1234")
        resp = self.client.post(self.url, {"username": "existing", "password": "strongpass!"})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.url = "/api/auth/login/"
        self.user = User.objects.create_user(username="testuser", password="pass1234")

    def test_valid_credentials_return_tokens(self) -> None:
        resp = self.client.post(self.url, {"username": "testuser", "password": "pass1234"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)

    def test_wrong_password_is_rejected(self) -> None:
        resp = self.client.post(self.url, {"username": "testuser", "password": "wrong"})
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_nonexistent_user_is_rejected(self) -> None:
        resp = self.client.post(self.url, {"username": "nobody", "password": "pass1234"})
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class MeViewTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="alice", password="pass1234", email="alice@example.com"
        )

    def test_authenticated_user_can_fetch_profile(self) -> None:
        self.client.force_authenticate(user=self.user)
        resp = self.client.get("/api/auth/me/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["username"], "alice")

    def test_unauthenticated_request_is_rejected(self) -> None:
        resp = self.client.get("/api/auth/me/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
