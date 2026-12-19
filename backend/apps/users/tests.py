import re
from io import StringIO
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib import admin
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError
from django.urls import reverse
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .admin import ClientAdmin
from .models import Client
from .views import make_email_verification_token
from apps.bookings.models import Booking
from apps.gift_certificates.models import GiftCertificateOrder
from apps.notifications.models import Notification
from apps.portfolio.models import PortfolioWork
from apps.schedule.models import Schedule
from apps.services.models import Service
from .management.commands.seed_demo import DEMO_PASSWORD


class AuthenticationTests(APITestCase):
    password = "Strong-Password-932!xyz"

    def setUp(self):
        cache.clear()

    def test_registration_tracks_consent_and_sends_verification_email(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "consent-client",
                "email": "consent-client@example.com",
                "password": self.password,
                "consent_accepted": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        user = Client.objects.get(username="consent-client")
        self.assertIsNotNone(user.consent_accepted_at)
        self.assertIsNone(user.email_verified_at)
        self.assertFalse(response.data["user"]["email_verified"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["consent-client@example.com"])
        self.assertIn("verify_email=", mail.outbox[0].body)

    def test_email_verification_and_resend_after_email_change(self):
        user = Client.objects.create_user(
            username="verify-client",
            email="verify-client@example.com",
            password=self.password,
        )
        invalid = self.client.post(
            reverse("verify_email"), {"token": "not-a-token"}, format="json"
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)

        valid = self.client.post(
            reverse("verify_email"),
            {"token": make_email_verification_token(user)},
            format="json",
        )
        self.assertEqual(valid.status_code, status.HTTP_200_OK, valid.data)
        user.refresh_from_db()
        self.assertIsNotNone(user.email_verified_at)

        self.client.force_authenticate(user)
        already = self.client.post(reverse("resend_verification"))
        self.assertEqual(already.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

        mail.outbox.clear()
        stale_token = make_email_verification_token(user)
        changed = self.client.patch(
            reverse("me"), {"email": "verify-client-new@example.com"}, format="json"
        )
        self.assertEqual(changed.status_code, status.HTTP_200_OK, changed.data)
        self.assertFalse(changed.data["email_verified"])
        user.refresh_from_db()
        self.assertIsNone(user.email_verified_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["verify-client-new@example.com"])

        stale = self.client.post(
            reverse("verify_email"), {"token": stale_token}, format="json"
        )
        self.assertEqual(stale.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertIsNone(user.email_verified_at)

        self.client.force_authenticate(user)
        resent = self.client.post(reverse("resend_verification"))
        self.assertEqual(resent.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 2)

    def test_logout_blacklists_refresh_token_and_validates_input(self):
        user = Client.objects.create_user(
            username="logout-client",
            email="logout-client@example.com",
            password=self.password,
        )
        tokens = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": self.password},
            format="json",
        ).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        missing = self.client.post(reverse("logout"), {}, format="json")
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            reverse("logout"), {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_205_RESET_CONTENT)
        refresh_response = self.client.post(
            reverse("token_refresh"), {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_password_change_checks_old_password_and_updates_credentials(self):
        user = Client.objects.create_user(
            username="change-password-client",
            email="change-password-client@example.com",
            password=self.password,
        )
        self.client.force_authenticate(user)
        wrong = self.client.post(
            reverse("password_change"),
            {"old_password": "wrong-password", "new_password": "Velvet-Comet-Orbit-7321!"},
            format="json",
        )
        self.assertEqual(wrong.status_code, status.HTTP_400_BAD_REQUEST)

        new_password = "Velvet-Comet-Orbit-7321!"
        changed = self.client.post(
            reverse("password_change"),
            {"old_password": self.password, "new_password": new_password},
            format="json",
        )
        self.assertEqual(changed.status_code, status.HTTP_200_OK, changed.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(new_password))
        self.client.force_authenticate(None)
        login = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": new_password},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)

    def test_password_reset_request_and_confirm_flow(self):
        user = Client.objects.create_user(
            username="reset-client",
            email="reset-client@example.com",
            password=self.password,
        )
        unknown = self.client.post(
            reverse("password_reset"), {"email": "unknown@example.com"}, format="json"
        )
        self.assertEqual(unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

        requested = self.client.post(
            reverse("password_reset"), {"email": user.email}, format="json"
        )
        self.assertEqual(requested.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        match = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[0].body)
        self.assertIsNotNone(match)
        uid, token = match.groups()

        bad = self.client.post(
            reverse("password_reset_confirm"),
            {"uid": uid, "token": "invalid-token", "new_password": "Lunar-Pebble-Canyon-9182!"},
            format="json",
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        new_password = "Lunar-Pebble-Canyon-9182!"
        confirmed = self.client.post(
            reverse("password_reset_confirm"),
            {"uid": uid, "token": token, "new_password": new_password},
            format="json",
        )
        self.assertEqual(confirmed.status_code, status.HTTP_200_OK, confirmed.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(new_password))

    def test_studio_info_endpoint_is_public(self):
        response = self.client.get(reverse("studio_info"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Zakolyuka")
        self.assertIn("address", response.data)
        self.assertIn("working_hours", response.data)
        self.assertIn("telegram_bot_username", response.data)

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


    def test_logout_cannot_blacklist_another_users_refresh_token(self):
        first = Client.objects.create_user(
            username="logout-first",
            email="logout-first@example.com",
            password=self.password,
        )
        second = Client.objects.create_user(
            username="logout-second",
            email="logout-second@example.com",
            password=self.password,
        )
        first_tokens = self.client.post(
            reverse("token_obtain_pair"),
            {"username": first.username, "password": self.password},
            format="json",
        ).data
        second_tokens = self.client.post(
            reverse("token_obtain_pair"),
            {"username": second.username, "password": self.password},
            format="json",
        ).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {first_tokens['access']}")

        denied = self.client.post(
            reverse("logout"), {"refresh": second_tokens["refresh"]}, format="json"
        )
        self.assertEqual(denied.status_code, status.HTTP_400_BAD_REQUEST)

        # The other user's refresh token must remain usable.
        refreshed = self.client.post(
            reverse("token_refresh"), {"refresh": second_tokens["refresh"]}, format="json"
        )
        self.assertEqual(refreshed.status_code, status.HTTP_200_OK, refreshed.data)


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
            PortfolioWork.objects.create(title="МАКЕТ — Уход и сияние", views_count=24)
            call_command("seed_demo", confirm=True, stdout=StringIO())
            self.assertEqual(PortfolioWork.objects.count(), 8)
            self.assertFalse(PortfolioWork.objects.filter(title__startswith="МАКЕТ").exists())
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
