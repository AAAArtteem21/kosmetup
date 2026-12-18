from datetime import date, time, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.bookings.models import Booking
from apps.services.models import Service
from apps.users.models import Client
from .models import GiftCertificateOrder


class GiftCertificateOrderApiTests(APITestCase):
    def setUp(self):
        self.client_user = Client.objects.create_user(
            username="certificate-client",
            email="certificate-client@example.com",
            password="Strong-Password-932!xyz",
        )
        self.other_client = Client.objects.create_user(
            username="certificate-other",
            email="certificate-other@example.com",
            password="Strong-Password-932!xyz",
        )
        self.cosmetologist = Client.objects.create_user(
            username="certificate-pro",
            email="certificate-pro@example.com",
            password="Strong-Password-932!xyz",
            role=Client.Role.COSMETOLOGIST,
        )
        self.list_url = reverse("gift-certificate-list")

    def create_order(self, **overrides):
        payload = {
            "amount": "500.00",
            "recipient_name": "Gift Recipient",
            "recipient_email": "recipient@example.com",
            "message": "Enjoy your treatment",
        }
        payload.update(overrides)
        return self.client.post(self.list_url, payload, format="json")

    def test_client_creates_order_with_server_assigned_buyer_and_status(self):
        self.client.force_authenticate(self.client_user)
        response = self.create_order(
            buyer=str(self.other_client.pk),
            status=GiftCertificateOrder.Status.ISSUED,
            code="SPOOFED",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        order = GiftCertificateOrder.objects.get(pk=response.data["id"])
        self.assertEqual(order.buyer, self.client_user)
        self.assertEqual(order.status, GiftCertificateOrder.Status.REQUESTED)
        self.assertIsNone(order.code)
        self.assertEqual(response.data["buyer_email"], self.client_user.email)

    def test_order_amount_is_limited_to_supported_range(self):
        self.client.force_authenticate(self.client_user)

        below_minimum = self.create_order(amount="499.99")
        above_maximum = self.create_order(amount="30000.01")

        self.assertEqual(below_minimum.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(above_maximum.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(GiftCertificateOrder.objects.exists())

    def test_orders_are_scoped_for_clients_and_visible_to_cosmetologist(self):
        own_order = GiftCertificateOrder.objects.create(
            buyer=self.client_user,
            amount="500.00",
            recipient_name="Own recipient",
            recipient_email="own@example.com",
        )
        GiftCertificateOrder.objects.create(
            buyer=self.other_client,
            amount="750.00",
            recipient_name="Other recipient",
            recipient_email="other-recipient@example.com",
        )

        self.client.force_authenticate(self.client_user)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [str(own_order.pk)])

        self.client.force_authenticate(self.cosmetologist)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_only_cosmetologist_can_issue_order_and_reissue_is_rejected(self):
        order = GiftCertificateOrder.objects.create(
            buyer=self.client_user,
            amount="500.00",
            recipient_name="Recipient",
            recipient_email="recipient@example.com",
        )
        issue_url = reverse("gift-certificate-issue", args=[order.pk])

        self.client.force_authenticate(self.client_user)
        denied = self.client.post(issue_url)
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.cosmetologist)
        issued = self.client.post(issue_url)
        self.assertEqual(issued.status_code, status.HTTP_200_OK, issued.data)
        self.assertEqual(issued.data["status"], GiftCertificateOrder.Status.ISSUED)
        self.assertRegex(issued.data["code"], r"^ZAK-[A-F0-9]{10}$")
        self.assertIsNotNone(issued.data["issued_at"])

        duplicate = self.client.post(issue_url)
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

    def _issued_order(self, **overrides):
        values = {
            "buyer": self.client_user,
            "amount": Decimal("500.00"),
            "recipient_name": "Recipient",
            "recipient_email": self.other_client.email,
            "status": GiftCertificateOrder.Status.ISSUED,
            "code": "ZAK-ABCDEF1234",
            "issued_at": timezone.now(),
            "expires_at": timezone.now() + timedelta(days=30),
        }
        values.update(overrides)
        return GiftCertificateOrder.objects.create(**values)

    def _completed_booking(self, client=None, total_price=Decimal("800.00")):
        service = Service.objects.create(
            name="Treatment",
            description="",
            price_min=total_price,
            price_max=total_price,
            duration_minutes=60,
        )
        return Booking.objects.create(
            client=client or self.other_client,
            service=service,
            date=date.today(),
            start_time=time(10),
            end_time=time(11),
            total_price=total_price,
            status=Booking.Status.COMPLETED,
            completed_on=date.today(),
        )

    def test_issue_sets_expiry_and_emails_code_to_recipient(self):
        order = GiftCertificateOrder.objects.create(
            buyer=self.client_user,
            amount=Decimal("500.00"),
            recipient_name="Recipient",
            recipient_email="recipient@example.com",
        )
        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.gift_certificates.views.send_mail") as send_mail_mock:
            response = self.client.post(
                reverse("gift-certificate-issue", args=[order.pk])
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        order.refresh_from_db()
        self.assertIsNotNone(order.expires_at)
        self.assertGreater(order.expires_at, timezone.now() + timedelta(days=364))
        self.assertIsNotNone(response.data["expires_at"])
        send_mail_mock.assert_called_once()
        self.assertEqual(
            send_mail_mock.call_args.kwargs["recipient_list"],
            ["recipient@example.com"],
        )
        self.assertIn(order.code, send_mail_mock.call_args.kwargs["message"])

    def test_lookup_requires_valid_code_and_staff_role(self):
        order = self._issued_order()
        lookup_url = reverse("gift-certificate-lookup")

        self.client.force_authenticate(self.client_user)
        denied = self.client.get(lookup_url, {"code": order.code})
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.cosmetologist)
        missing = self.client.get(lookup_url)
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        unknown = self.client.get(lookup_url, {"code": "ZAK-0000000000"})
        self.assertEqual(unknown.status_code, status.HTTP_400_BAD_REQUEST)
        found = self.client.get(lookup_url, {"code": order.code.lower()})
        self.assertEqual(found.status_code, status.HTTP_200_OK, found.data)
        self.assertEqual(found.data["id"], str(order.pk))
        self.assertTrue(found.data["is_usable"])
        self.assertFalse(found.data["is_expired"])

    def test_redeem_applies_certificate_to_completed_booking_after_procedure(self):
        order = self._issued_order()
        booking = self._completed_booking(total_price=Decimal("800.00"))
        redeem_url = reverse("gift-certificate-redeem")

        self.client.force_authenticate(self.cosmetologist)
        response = self.client.post(
            redeem_url,
            {"code": order.code, "booking": str(booking.pk)},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["certificate"]["status"], "redeemed")
        self.assertEqual(response.data["booking"]["certificate_amount"], "500.00")
        self.assertEqual(response.data["booking"]["amount_due"], "300.00")
        order.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(order.status, GiftCertificateOrder.Status.REDEEMED)
        self.assertIsNotNone(order.redeemed_at)
        self.assertEqual(booking.certificate, order)
        self.assertEqual(booking.certificate_amount, Decimal("500.00"))

        detail = self.client.get(reverse("booking-detail", args=[booking.pk]))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["amount_due"], "300.00")
        self.assertEqual(str(detail.data["certificate"]), str(order.pk))

        again = self.client.post(
            redeem_url,
            {"code": order.code, "booking": str(booking.pk)},
            format="json",
        )
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

        second_order = self._issued_order(code="ZAK-1234567890")
        duplicate_booking = self.client.post(
            redeem_url,
            {"code": second_order.code, "booking": str(booking.pk)},
            format="json",
        )
        self.assertEqual(duplicate_booking.status_code, status.HTTP_400_BAD_REQUEST)

    def test_redeem_rejects_wrong_role_status_expiry_and_client(self):
        redeem_url = reverse("gift-certificate-redeem")
        completed = self._completed_booking()
        issued = self._issued_order()

        self.client.force_authenticate(self.client_user)
        denied = self.client.post(
            redeem_url,
            {"code": issued.code, "booking": str(completed.pk)},
            format="json",
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.cosmetologist)
        missing = self.client.post(redeem_url, {}, format="json")
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        requested = self._issued_order(
            code="ZAK-REQ0000001", status=GiftCertificateOrder.Status.REQUESTED
        )
        not_issued = self.client.post(
            redeem_url,
            {"code": requested.code, "booking": str(completed.pk)},
            format="json",
        )
        self.assertEqual(not_issued.status_code, status.HTTP_400_BAD_REQUEST)

        expired = self._issued_order(
            code="ZAK-EXP0000001", expires_at=timezone.now() - timedelta(days=1)
        )
        expired_response = self.client.post(
            redeem_url,
            {"code": expired.code, "booking": str(completed.pk)},
            format="json",
        )
        self.assertEqual(expired_response.status_code, status.HTTP_400_BAD_REQUEST)

        pending_booking = self._completed_booking(client=self.client_user)
        pending_booking.status = Booking.Status.PENDING
        pending_booking.save(update_fields=["status"])
        pending_response = self.client.post(
            redeem_url,
            {"code": issued.code, "booking": str(pending_booking.pk)},
            format="json",
        )
        self.assertEqual(pending_response.status_code, status.HTTP_400_BAD_REQUEST)

        stranger_order = self._issued_order(
            code="ZAK-STR0000001", recipient_email="stranger@example.com"
        )
        wrong_client = self.client.post(
            redeem_url,
            {"code": stranger_order.code, "booking": str(completed.pk)},
            format="json",
        )
        self.assertEqual(wrong_client.status_code, status.HTTP_400_BAD_REQUEST)

        stranger_order.refresh_from_db()
        self.assertEqual(stranger_order.status, GiftCertificateOrder.Status.ISSUED)
