from rest_framework.routers import DefaultRouter
from .views import BookingViewSet, ExpenseViewSet, WaitlistEntryViewSet

router = DefaultRouter()
router.register("bookings", BookingViewSet, basename="booking")
router.register("expenses", ExpenseViewSet, basename="expense")
router.register("waitlist", WaitlistEntryViewSet, basename="waitlist")

urlpatterns = router.urls
