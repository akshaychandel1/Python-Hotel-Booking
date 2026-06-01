from typing import Any

from rest_framework import serializers

from .models import Role, User


class SignupSerializer(serializers.ModelSerializer[User]):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "first_name", "last_name", "role")
        read_only_fields = ("id",)

    def validate_role(self, value: str) -> str:
        request = self.context.get("request")
        if value == Role.MANAGER:
            if not (request and request.user.is_authenticated and request.user.is_manager):
                raise serializers.ValidationError(
                    "Only an existing manager can create a manager account."
                )
        return value

    def create(self, validated_data: dict[str, Any]) -> User:
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer[User]):
    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "role")
        read_only_fields = ("id", "role")
