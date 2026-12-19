import base64
import tempfile
from datetime import date, time, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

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
            name="Facial", description="Care", price_min=Decimal("45.00"),
            price_max=Decimal("70.00"), duration_minutes=60,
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
            "name": "Peel", "description": "Gentle", "price_min": "70.00",
            "price_max": "120.00", "price_unit": "за 1 мл",
            "material_cost": "8.50", "duration_minutes": 45,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        service_id = response.data["id"]
        self.assertEqual(response.data["material_cost"], "8.50")
        self.assertEqual(response.data["price_min"], "70.00")
        self.assertEqual(response.data["price_max"], "120.00")
        self.assertEqual(response.data["price_unit"], "за 1 мл")
        self.assertEqual(response.data["price_note"], Service.PRICE_NOTE)

        response = self.client.patch(
            reverse("service-detail", args=[service_id]),
            {"price_min": "75.00", "price_max": "90.00"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["price_min"], "75.00")
        self.assertEqual(response.data["price_max"], "90.00")
        self.assertEqual(response.data["price_unit"], "за 1 мл")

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
            "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEklEQVR4nGM8Ma2CgYGBiQEMABaCAdrnCreoAAAAAElFTkSuQmCC"
        )
        response = self.client.post(
            reverse("service-list"),
            {
                "name": "Lips",
                "description": "Lip treatment",
                "price_min": "70.00",
                "price_max": "90.00",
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
            "price_min": "70.00",
            "price_max": "90.00",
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

    def test_anonymous_visitor_can_read_only_active_services(self):
        inactive = Service.objects.create(
            name="Archived", description="Hidden", price_min=Decimal("10.00"),
            price_max=Decimal("15.00"), duration_minutes=15, is_active=False,
        )
        anonymous = self.client_class()
        listed = anonymous.get(reverse("service-list"))
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual([str(item["id"]) for item in listed.data], [str(self.service.pk)])
        self.assertNotIn("material_cost", listed.data[0])

        detail = anonymous.get(reverse("service-detail", args=[self.service.pk]))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        hidden = anonymous.get(reverse("service-detail", args=[inactive.pk]))
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)

    def test_service_image_upload_rejects_corrupt_or_mismatched_content(self):
        self.client.force_authenticate(self.cosmetologist)
        payload = {
            "name": "Invalid files",
            "description": "Validation",
            "price_min": "70.00",
            "price_max": "90.00",
            "duration_minutes": "45",
        }
        corrupt = self.client.post(
            reverse("service-list"),
            {
                **payload,
                "image": SimpleUploadedFile("fake.png", b"not an image", content_type="image/png"),
            },
            format="multipart",
        )
        self.assertEqual(corrupt.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", corrupt.data)

        gif_bytes = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==")
        mismatched = self.client.post(
            reverse("service-list"),
            {
                **payload,
                "image": SimpleUploadedFile("disguised.jpg", gif_bytes, content_type="image/jpeg"),
            },
            format="multipart",
        )
        self.assertEqual(mismatched.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", mismatched.data)
        self.assertFalse(Service.objects.filter(name="Invalid files").exists())

    def test_database_rejects_negative_price_and_zero_duration(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Service.objects.create(
                name="Invalid price", description="", price_min=Decimal("-1.00"),
                price_max=Decimal("10.00"), duration_minutes=30,
            )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Service.objects.create(
                name="Invalid duration", description="", price_min=Decimal("1.00"),
                price_max=Decimal("1.00"), duration_minutes=0,
            )

    def test_price_range_unit_and_note_rules(self):
        self.client.force_authenticate(self.cosmetologist)
        payload = {
            "name": "Bio",
            "description": "Care",
            "price_min": "100.00",
            "price_max": "50.00",
            "duration_minutes": 30,
        }
        reversed_range = self.client.post(reverse("service-list"), payload, format="json")
        self.assertEqual(reversed_range.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("price_max", reversed_range.data)

        blank_unit = self.client.post(
            reverse("service-list"),
            {**payload, "price_max": "200.00", "price_unit": "   "},
            format="json",
        )
        self.assertEqual(blank_unit.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("price_unit", blank_unit.data)

        default_unit = self.client.post(
            reverse("service-list"),
            {**payload, "price_max": "200.00"},
            format="json",
        )
        self.assertEqual(default_unit.status_code, status.HTTP_201_CREATED, default_unit.data)
        self.assertEqual(default_unit.data["price_unit"], Service.DEFAULT_PRICE_UNIT)
        self.assertEqual(default_unit.data["price_note"], Service.PRICE_NOTE)
        self.assertEqual(default_unit.data["price_min"], "100.00")
        self.assertEqual(default_unit.data["price_max"], "200.00")

        update_invalid = self.client.patch(
            reverse("service-detail", args=[default_unit.data["id"]]),
            {"price_min": "250.00"},
            format="json",
        )
        self.assertEqual(update_invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("price_max", update_invalid.data)

    def test_price_note_and_unit_are_exposed_to_clients_and_anonymous(self):
        self.service.price_unit = "за 1 мл"
        self.service.save(update_fields=["price_unit"])
        anonymous = self.client_class()
        detail = anonymous.get(reverse("service-detail", args=[self.service.pk]))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["price_min"], "45.00")
        self.assertEqual(detail.data["price_max"], "70.00")
        self.assertEqual(detail.data["price_unit"], "за 1 мл")
        self.assertEqual(detail.data["price_note"], Service.PRICE_NOTE)
        self.assertNotIn("material_cost", detail.data)

    def test_database_rejects_reversed_range_and_negative_material_cost(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Service.objects.create(
                name="Reversed", description="", price_min=Decimal("20.00"),
                price_max=Decimal("10.00"), duration_minutes=30,
            )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Service.objects.create(
                name="Negative materials", description="", price_min=Decimal("10.00"),
                price_max=Decimal("10.00"), material_cost=Decimal("-1.00"),
                duration_minutes=30,
            )


class ImageUploadSecurityTests(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory(prefix="kosmetup-image-security-")
        self.addCleanup(self.media_dir.cleanup)
        media_settings = override_settings(MEDIA_ROOT=Path(self.media_dir.name))
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.cosmetologist = Client.objects.create_user(
            username="image-security-pro",
            email="image-security-pro@example.com",
            password="Strong-Password-932!xyz",
            role=Client.Role.COSMETOLOGIST,
        )

    def test_image_with_excessive_resolution_is_rejected(self):
        image_bytes = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEklEQVR4nGM8Ma2CgYGBiQEMABaCAdrnCreoAAAAAElFTkSuQmCC"
        )
        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.services.validators.MAX_IMAGE_PIXELS", 0):
            response = self.client.post(
                reverse("service-list"),
                {
                    "name": "Lips",
                    "description": "Lip treatment",
                    "price_min": "70.00",
                    "price_max": "90.00",
                    "duration_minutes": "45",
                    "image": SimpleUploadedFile(
                        "lips.png", image_bytes, content_type="image/png"
                    ),
                },
                format="multipart",
            )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data)
