from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


@override_settings(PUBLIC_API_DOCS=True)
class OpenApiEndpointTests(APITestCase):
    def test_schema_includes_project_api_routes(self):
        response = self.client.get(reverse("schema"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("post", response.data["paths"]["/api/auth/register/"])
        self.assertIn("get", response.data["paths"]["/api/schedule/availability/"])
        self.assertIn("/api/bookings/bookings/", response.data["paths"])

    def test_swagger_and_redoc_pages_render(self):
        swagger = self.client.get(reverse("swagger-ui"))
        redoc = self.client.get(reverse("redoc"))

        self.assertEqual(swagger.status_code, status.HTTP_200_OK)
        self.assertEqual(redoc.status_code, status.HTTP_200_OK)


class HealthEndpointTests(APITestCase):
    def test_health_endpoint_is_public_and_reports_service_status(self):
        response = self.client.get(reverse("health"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_endpoint_only_accepts_get(self):
        response = self.client.post(reverse("health"))

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class ProductionMediaServingTests(APITestCase):
    def test_media_is_served_when_explicitly_enabled(self):
        with TemporaryDirectory() as media_dir:
            Path(media_dir, "portfolio-test.txt").write_text("public image storage")
            with override_settings(SERVE_MEDIA_FILES=True, MEDIA_ROOT=media_dir):
                response = self.client.get("/media/portfolio-test.txt")
                content = b"".join(response.streaming_content)
                response.close()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(content, b"public image storage")

    @override_settings(SERVE_MEDIA_FILES=False, DEBUG=False)
    def test_media_is_not_served_when_disabled_in_production(self):
        response = self.client.get("/media/portfolio-test.txt")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class RenderCorsTests(APITestCase):
    @override_settings(
        CORS_ALLOWED_ORIGINS=["https://site.example.onrender.com"],
        PUBLIC_API_DOCS=True,
    )
    def test_static_site_origin_can_make_api_requests(self):
        response = self.client.options(
            "/api/schema/",
            HTTP_ORIGIN="https://site.example.onrender.com",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Access-Control-Allow-Origin"],
            "https://site.example.onrender.com",
        )
