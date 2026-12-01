import base64
import tempfile
from datetime import date, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.db import IntegrityError, transaction
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import Client
from .models import Service


class ServiceApiTests(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory(prefix="kosmetup-service-tests-")
        self.addCleanup(self.media_dir.cleanup)
        media_settings = override_settings(MEDIA_ROOT=Path(self.media_dir.name))
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.client_user = Client.objects.create_user(
            username="service-client", email="service-client@example.com",
            password="Strong-Password-932!xyz",
        )
        self.cosmetologist = Client.objects.create_user(
            username="service-pro", email="service-pro@example.com",
            password="Strong-Password-932!xyz", role=Client.Role.COSMETOLOGIST,
        )
        self.service = Service.objects.create(
            name="Facial", description="Care", cost=Decimal("45.00"),
            duration_minutes=60,
        )

    def test_client_can_browse_active_service_but_not_inactive_service(self):
        self.client.force_authenticate(self.client_user)
        self.service.is_active = False
        self.service.save(update_fields=["is_active"])

        self.assertEqual(self.client.get(reverse("service-list")).data, [])
        self.assertEqual(
            self.client.get(reverse("service-detail", args=[self.service.pk])).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_cosmetologist_can_create_update_and_soft_delete_service(self):
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.post(reverse("service-list"), {
            "name": "Peel", "description": "Gentle", "cost": "70.00",
            "material_cost": "8.50", "duration_minutes": 45,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        service_id = response.data["id"]
        self.assertEqual(response.data["material_cost"], "8.50")

        response = self.client.patch(
            reverse("service-detail", args=[service_id]),
            {"cost": "75.00"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["cost"], "75.00")

        self.client.force_authenticate(self.client_user)
        public_response = self.client.get(reverse("service-detail", args=[service_id]))
        self.assertNotIn("material_cost", public_response.data)

        self.client.force_authenticate(self.cosmetologist)
        response = self.client.delete(reverse("service-detail", args=[service_id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Service.objects.get(pk=service_id).is_active)

    def test_anonymous_write_is_rejected_without_server_error(self):
        response = self.client.post(reverse("service-list"), {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cosmetologist_can_upload_and_replace_service_image(self):
        self.client.force_authenticate(self.cosmetologist)
        image_bytes = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jXioAAAAASUVORK5CYII="
        )
        response = self.client.post(
            reverse("service-list"),
            {
                "name": "Lips",
                "description": "Lip treatment",
                "cost": "70.00",
                "duration_minutes": "45",
                "image": SimpleUploadedFile("lips.png", image_bytes, content_type="image/png"),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        service = Service.objects.get(pk=response.data["id"])
        previous_image = service.image.name
        self.assertTrue(service.image.storage.exists(previous_image))
        self.assertTrue(response.data["image"].endswith(previous_image))

        response = self.client.patch(
            reverse("service-detail", args=[service.pk]),
            {"image": SimpleUploadedFile("new-lips.png", image_bytes, content_type="image/png")},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["image"].endswith("new-lips.png"))
        service.refresh_from_db()
        self.assertNotEqual(service.image.name, previous_image)
        self.assertFalse(service.image.storage.exists(previous_image))
        self.assertTrue(service.image.storage.exists(service.image.name))

    def test_service_image_upload_rejects_unsupported_and_oversized_files(self):
        self.client.force_authenticate(self.cosmetologist)
        payload = {
            "name": "Lips",
            "description": "Lip treatment",
            "cost": "70.00",
            "duration_minutes": "45",
        }
        unsupported = self.client.post(
            reverse("service-list"),
            {**payload, "image": SimpleUploadedFile("lips.gif", b"gif", content_type="image/gif")},
            format="multipart",
        )
        self.assertEqual(unsupported.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", unsupported.data)

        oversized = self.client.post(
            reverse("service-list"),
            {
                **payload,
                "image": SimpleUploadedFile(
                    "lips.jpg",
                    b"x" * (8 * 1024 * 1024 + 1),
                    content_type="image/jpeg",
                ),
            },
            format="multipart",
        )
        self.assertEqual(oversized.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", oversized.data)

    def test_database_rejects_negative_price_and_zero_duration(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Service.objects.create(
                name="Invalid price", description="", cost=Decimal("-1.00"),
                duration_minutes=30,
            )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Service.objects.create(
                name="Invalid duration", description="", cost=Decimal("1.00"),
                duration_minutes=0,
            )
