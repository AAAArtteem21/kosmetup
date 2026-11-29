from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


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
