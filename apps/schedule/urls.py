from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import AvailabilityView, ScheduleExceptionViewSet, ScheduleViewSet

router = DefaultRouter()

router.register(
    r"schedule",
    ScheduleViewSet,
    basename="schedule",
)
router.register(
    r"exceptions",
    ScheduleExceptionViewSet,
    basename="schedule-exception",
)

urlpatterns = [path("availability/", AvailabilityView.as_view(), name="availability")] + router.urls
