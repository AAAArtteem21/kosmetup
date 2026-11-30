from rest_framework.routers import DefaultRouter

from .views import GiftCertificateOrderViewSet


router = DefaultRouter()
router.register("certificates", GiftCertificateOrderViewSet, basename="gift-certificate")
urlpatterns = router.urls
