from io import StringIO
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib import admin
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError
from django.urls import reverse
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .admin import ClientAdmin
from .models import Client
from apps.bookings.models import Booking
from apps.gift_certificates.models import GiftCertificateOrder
from apps.notifications.models import Notification
from apps.portfolio.models import PortfolioWork
from apps.schedule.models import Schedule
from apps.services.models import Service
from .management.commands.seed_demo import DEMO_PASSWORD


class AuthenticationTests(APITestCase):
    password = "Strong-Password-932!xyz"

    def test_registration_creates_user_and_returns_tokens(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "new-client",
                "email": "new-client@example.com",
                "password": self.password,
                "first_name": "New",
                "last_name": "Client",
                "is_staff": True,
                "role": Client.Role.COSMETOLOGIST,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertNotIn("password", response.data["user"])
        user = Client.objects.get(username="new-client")
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(user.role, Client.Role.CLIENT)
        self.assertFalse(user.is_staff)

    def test_registration_rejects_weak_password(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "new-client",
                "email": "new-client@example.com",
                "password": "password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Client.objects.filter(username="new-client").exists())

    def test_token_authenticates_me_endpoint(self):
        user = Client.objects.create_user(
            username="existing-client",
            email="existing-client@example.com",
            password=self.password,
        )
        token_response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": self.password},
            format="json",
        )

        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token_response.data['access']}"
        )
        response = self.client.get(reverse("me"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(user.id))

    def test_me_requires_authentication(self):
        response = self.client.get(reverse("me"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_update_changes_allowed_fields_but_not_role_or_username(self):
        user = Client.objects.create_user(
            username="profile-client",
            email="profile-client@example.com",
            password=self.password,
        )
        self.client.force_authenticate(user)

        response = self.client.patch(
            reverse("me"),
            {
                "email": "updated@example.com",
                "first_name": "Updated",
                "care_notes": "Sensitive skin",
                "username": "changed-username",
                "role": Client.Role.COSMETOLOGIST,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        user.refresh_from_db()
        self.assertEqual(user.email, "updated@example.com")
        self.assertEqual(user.first_name, "Updated")
        self.assertEqual(user.care_notes, "Sensitive skin")
        self.assertEqual(user.username, "profile-client")
        self.assertEqual(user.role, Client.Role.CLIENT)

    def test_client_is_registered_with_user_admin(self):
        self.assertIsInstance(admin.site._registry[Client], ClientAdmin)

    def test_only_one_cosmetologist_account_is_allowed(self):
        Client.objects.create_user(
            username="first-cosmetologist",
            email="first-cosmetologist@example.com",
            password=self.password,
            role=Client.Role.COSMETOLOGIST,
        )
        second_user = Client.objects.create_user(
            username="second-cosmetologist",
            email="second-cosmetologist@example.com",
            password=self.password,
        )

        second_user.role = Client.Role.COSMETOLOGIST
        with self.assertRaises(IntegrityError):
            second_user.save(update_fields=["role"])

    def test_admin_action_refuses_to_assign_a_second_cosmetologist(self):
        Client.objects.create_user(
            username="first-cosmetologist",
            email="first-cosmetologist@example.com",
            password=self.password,
            role=Client.Role.COSMETOLOGIST,
        )
        second_user = Client.objects.create_user(
            username="second-cosmetologist",
            email="second-cosmetologist@example.com",
            password=self.password,
        )
        superuser = Client.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password=self.password,
        )
        client_admin = ClientAdmin(Client, admin.site)

        with patch.object(client_admin, "message_user") as message_user:
            client_admin.grant_cosmetologist_role(
                SimpleNamespace(user=superuser),
                Client.objects.filter(pk=second_user.pk),
            )

        second_user.refresh_from_db()
        self.assertEqual(second_user.role, Client.Role.CLIENT)
        message_user.assert_called_once()


class SeedDemoCommandTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory(prefix="zakolyuka-seed-tests-")
        self.addCleanup(self.media_dir.cleanup)

    def test_seed_command_requires_confirmation_before_writing(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())

        self.assertFalse(Client.objects.exists())

    def test_seed_command_is_idempotent_and_only_resets_password_on_request(self):
        with override_settings(MEDIA_ROOT=self.media_dir.name):
            call_command("seed_demo", confirm=True, stdout=StringIO())
            counts = (
                Client.objects.count(),
                Service.objects.count(),
                Schedule.objects.count(),
                Booking.objects.count(),
                Notification.objects.count(),
                GiftCertificateOrder.objects.count(),
                PortfolioWork.objects.count(),
            )
            demo_client = Client.objects.get(username="demo_client")
            demo_client.set_password("Changed-by-user-902!pass")
            demo_client.save(update_fields=["password"])

            call_command("seed_demo", confirm=True, stdout=StringIO())
            self.assertEqual(
                (
                    Client.objects.count(),
                    Service.objects.count(),
                    Schedule.objects.count(),
                    Booking.objects.count(),
                    Notification.objects.count(),
                    GiftCertificateOrder.objects.count(),
                    PortfolioWork.objects.count(),
                ),
                counts,
            )
            demo_client.refresh_from_db()
            self.assertTrue(demo_client.check_password("Changed-by-user-902!pass"))

            call_command(
                "seed_demo",
                confirm=True,
                reset_passwords=True,
                stdout=StringIO(),
            )
            demo_client.refresh_from_db()
            self.assertTrue(demo_client.check_password(DEMO_PASSWORD))
