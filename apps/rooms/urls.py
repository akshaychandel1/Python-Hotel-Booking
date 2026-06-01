from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AmenityViewSet, RoomCategoryViewSet, RoomViewSet

router = DefaultRouter()
router.register("rooms", RoomViewSet, basename="room")
router.register("categories", RoomCategoryViewSet, basename="category")
router.register("amenities", AmenityViewSet, basename="amenity")

urlpatterns = [
    path("", include(router.urls)),
]
