from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView


class IsManager(BasePermission):
    """Allows access only to users with the manager role."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_manager  # type: ignore[union-attr]
        )


class IsOwnerOrManager(BasePermission):
    """Object-level: allows access to the owner of an object or a manager."""

    def has_object_permission(self, request: Request, view: APIView, obj: object) -> bool:
        if request.user and request.user.is_authenticated and request.user.is_manager:  # type: ignore[union-attr]
            return True
        return getattr(obj, "guest", None) == request.user
