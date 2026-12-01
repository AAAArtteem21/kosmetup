from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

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
