from datetime import date, time, timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import Client
from .models import Service


class ServiceApiTests(APITestCase):
    def setUp(self):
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
