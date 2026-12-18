from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.http import Http404, JsonResponse
from django.views.decorators.http import require_GET
from django.views.static import serve as serve_static_file
from rest_framework.permissions import AllowAny
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from apps.users.views import (
    LogoutView,
    MeView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
    ResendVerificationView,
    StudioInfoView,
    ThrottledTokenObtainPairView,
    ThrottledTokenRefreshView,
    VerifyEmailView,
)


def serve_media_file(request, path):
    if not settings.DEBUG and not settings.SERVE_MEDIA_FILES:
        raise Http404
    return serve_static_file(request, path, document_root=settings.MEDIA_ROOT)


@require_GET
def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path(
        "api/schema/",
        SpectacularAPIView.as_view(permission_classes=[AllowAny]),
        name="schema",
    ),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[AllowAny]),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema", permission_classes=[AllowAny]),
        name="redoc",
    ),
    path("api/auth/register/", RegisterView.as_view(), name="register"),
    path("api/auth/token/", ThrottledTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", ThrottledTokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/token/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("api/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/auth/me/", MeView.as_view(), name="me"),
    path("api/auth/password/change/", PasswordChangeView.as_view(), name="password_change"),
    path("api/auth/password/reset/", PasswordResetRequestView.as_view(), name="password_reset"),
    path("api/auth/password/reset/confirm/", PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("api/auth/verify-email/", VerifyEmailView.as_view(), name="verify_email"),
    path("api/auth/resend-verification/", ResendVerificationView.as_view(), name="resend_verification"),
    path("api/studio/", StudioInfoView.as_view(), name="studio_info"),
    path("api/services/", include("apps.services.urls")),
    path("api/schedule/", include("apps.schedule.urls")),
    path("api/bookings/", include("apps.bookings.urls")),
    path("api/gift-certificates/", include("apps.gift_certificates.urls")),
    path("api/notifications/", include("apps.notifications.urls")),
    path("api/portfolio/", include("apps.portfolio.urls")),
    path("media/<path:path>", serve_media_file, name="media-file"),
]
