# Step 2 — User Authentication

## Goal

Implement secure signup, login, and role-based access control using a custom `User` model and JWT tokens.

## Key Files

```
apps/accounts/
├── models.py        ← custom User model with role field
├── serializers.py   ← signup / token serializers
├── views.py         ← SignupView, LoginView
├── permissions.py   ← IsManager, IsGuest helpers
├── urls.py
└── tests/
    └── test_auth.py
```

## Custom User Model

```python
# apps/accounts/models.py
class Role(models.TextChoices):
    GUEST   = "guest",   "Guest"
    MANAGER = "manager", "Manager"

class User(AbstractUser):
    role: models.CharField = models.CharField(
        max_length=10, choices=Role.choices, default=Role.GUEST
    )

    @property
    def is_manager(self) -> bool:
        return self.role == Role.MANAGER
```

`AbstractUser` gives us the standard fields (`username`, `email`, `password`, `is_staff`, …) so we only add what we need: a `role` field.

## Why JWT?

Session-based auth stores state on the server, which creates problems for horizontal scaling. JWT tokens are stateless — the server validates the signature without a database lookup on every request. We use `djangorestframework-simplejwt` which handles:

- `/api/auth/token/` — obtain access + refresh pair
- `/api/auth/token/refresh/` — rotate access token
- Automatic expiry (access: 5 min, refresh: 1 day by default)

## Signup Endpoint

```
POST /api/auth/signup/
{
    "username": "alice",
    "email": "alice@example.com",
    "password": "s3cr3t!",
    "role": "guest"   ← optional, defaults to guest
}
```

The serializer validates that `role` is not `manager` unless the request comes from an existing manager (prevents privilege escalation at signup).

```python
# apps/accounts/serializers.py (excerpt)
class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_role(self, value: str) -> str:
        request = self.context.get("request")
        if value == Role.MANAGER:
            if not (request and request.user.is_authenticated and request.user.is_manager):
                raise serializers.ValidationError(
                    "Only a manager can create a manager account."
                )
        return value

    def create(self, validated_data: dict) -> User:
        return User.objects.create_user(**validated_data)
```

## Role-Based Permissions

```python
# apps/accounts/permissions.py
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

class IsManager(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.is_manager)
```

Usage in views:

```python
class RoomCreateView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated, IsManager]
```

## API Endpoints

| Method | URL | Auth | Description |
|--------|-----|------|-------------|
| POST | `/api/auth/signup/` | None | Register new user |
| POST | `/api/auth/login/` | None | Get JWT token pair |
| POST | `/api/auth/token/refresh/` | Refresh token | Rotate access token |

## Security Considerations

- Passwords are stored as bcrypt hashes via Django's `create_user`.
- The access token is short-lived (5 min); refresh tokens are rotated on use.
- `SIMPLE_JWT["ROTATE_REFRESH_TOKENS"] = True` ensures a stolen refresh token can only be used once.

## Next Step

[Step 3 — Room Management](03-room-management.md)
