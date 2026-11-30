from rest_framework.routers import DefaultRouter

from .views import PortfolioWorkViewSet

router = DefaultRouter()
router.register("works", PortfolioWorkViewSet, basename="portfolio-work")

urlpatterns = router.urls

