from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from decimal import Decimal
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.db import IntegrityError, connection, connections, transaction
from django.db import close_old_connections
from django.urls import reverse
from django.test import TransactionTestCase
from rest_framework import serializers, status
from rest_framework.test import APITestCase

from apps.notifications.models import Notification
from apps.services.models import Service
from apps.users.models import Client
from apps.schedule.models import Schedule
from .serializers import BookingSerializer
from .models import Booking


def future_date():
    today = date.today()
    return today + timedelta(days=1)


class BookingApiTests(APITestCase):
    def setUp(self):
        self.client_user = Client.objects.create_user(
            username="booking-client", email="booking-client@example.com",
            password="Strong-Password-932!xyz",
        )
        self.cosmetologist = Client.objects.create_user(
            username="booking-pro", email="booking-pro@example.com",
            password="Strong-Password-932!xyz", role=Client.Role.COSMETOLOGIST,
        )
        self.service = Service.objects.create(
            name="Facial", description="", cost=Decimal("80.00"),
            duration_minutes=60,
        )
        self.day = future_date()
        Schedule.objects.create(
            weekday=self.day.weekday(), start_time=time(9), end_time=time(17),
        )

    def create_booking(self, start="10:00", service=None):
        return self.client.post(reverse("booking-list"), {
            "service": str((service or self.service).pk),
            "date": self.day.isoformat(), "start_time": start,
            "contact_method": "telegram", "contact_value": self.client_user.username,
        }, format="json")

    def test_client_can_book_and_price_duration_are_taken_from_service(self):
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            response = self.create_booking()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        booking = Booking.objects.get(pk=response.data["id"])
        self.assertEqual(booking.end_time, time(11))
        self.assertEqual(booking.total_price, Decimal("80.00"))
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertTrue(Notification.objects.filter(
            booking=booking, notification_type=Notification.NotificationType.BOOKING_CREATED,
        ).exists())
        self.assertEqual(
            Notification.objects.get(booking=booking).message,
            "\u0412\u0430\u0448\u0430 \u0437\u0430\u043f\u0438\u0441\u044c \u0441\u043e\u0437\u0434\u0430\u043d\u0430",
        )

    def test_conflicting_booking_is_rejected_but_cancelled_booking_does_not_conflict(self):
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            first = self.create_booking()
        self.assertEqual(first.status_code, status.HTTP_201_CREATED, first.data)
        with patch("apps.bookings.views.send_notification.delay"):
            conflict = self.create_booking()
        self.assertEqual(conflict.status_code, status.HTTP_400_BAD_REQUEST)
        self.client.force_authenticate(self.cosmetologist)
        Booking.objects.filter(pk=first.data["id"]).update(status=Booking.Status.CANCELLED)

        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            response = self.create_booking()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_client_cannot_book_inactive_service_or_as_cosmetologist(self):
        self.client.force_authenticate(self.client_user)
        self.service.is_active = False
        self.service.save(update_fields=["is_active"])
        self.assertEqual(self.create_booking().status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(self.cosmetologist)
        self.assertEqual(self.create_booking().status_code, status.HTTP_403_FORBIDDEN)

    def test_cosmetologist_confirms_then_completes_and_client_cancels_pending(self):
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            created = self.create_booking()
        booking_id = created.data["id"]

        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.bookings.views.send_notification.delay"):
            confirmed = self.client.post(reverse("booking-confirm", args=[booking_id]))
        self.assertEqual(confirmed.status_code, status.HTTP_200_OK)
        self.assertEqual(Booking.objects.get(pk=booking_id).status, Booking.Status.CONFIRMED)

        completed = self.client.post(reverse("booking-complete", args=[booking_id]))
        self.assertEqual(completed.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Booking.objects.get(pk=booking_id).status, Booking.Status.COMPLETED)

        with patch("apps.bookings.views.send_notification.delay"):
            invalid_cancel = self.client.post(reverse("booking-cancel", args=[booking_id]))
        self.assertEqual(invalid_cancel.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            pending = self.create_booking(start="12:00")
            cancelled = self.client.post(reverse(
                "booking-cancel", args=[pending.data["id"]]
            ))
        self.assertEqual(cancelled.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(
            Booking.objects.get(pk=pending.data["id"]).status,
            Booking.Status.CANCELLED,
        )

    def test_cosmetologist_can_partially_update_a_future_booking(self):
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            created = self.create_booking()
        new_service = Service.objects.create(
            name="Short treatment", description="", cost=Decimal("40.00"),
            duration_minutes=45,
        )
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.patch(
            reverse("booking-detail", args=[created.data["id"]]),
            {"service": str(new_service.pk)}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        updated = Booking.objects.get(pk=created.data["id"])
        self.assertEqual(updated.end_time, time(10, 45))
        self.assertEqual(updated.total_price, Decimal("40.00"))

    def test_client_only_sees_own_bookings_and_cancel_is_scoped(self):
        another_client = Client.objects.create_user(
            username="another-booking-client", email="another-booking@example.com",
            password="Strong-Password-932!xyz",
        )
        booking = Booking.objects.create(
            client=another_client, service=self.service, date=self.day,
            start_time=time(10), end_time=time(11), total_price=self.service.cost,
        )
        self.client.force_authenticate(self.client_user)
        self.assertEqual(self.client.get(reverse("booking-list")).data, [])
        response = self.client.post(reverse("booking-cancel", args=[booking.pk]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_statistics_revenue_average_and_popular_services(self):
        for amount, booking_date in ((Decimal("80.00"), self.day), (Decimal("120.00"), self.day + timedelta(days=1))):
            Booking.objects.create(
                client=self.client_user, service=self.service, date=booking_date,
                start_time=time(10), end_time=time(11), status=Booking.Status.COMPLETED,
                total_price=amount,
            )
        Booking.objects.create(
            client=self.client_user, service=self.service, date=self.day,
            start_time=time(12), end_time=time(13), total_price=Decimal("80.00"),
        )
        self.client.force_authenticate(self.cosmetologist)

        revenue = self.client.get(reverse("booking-revenue"))
        self.assertEqual(revenue.status_code, status.HTTP_200_OK)
        self.assertEqual(revenue.data["total_revenue"], Decimal("200.00"))
        self.assertEqual(revenue.data["average_check"], Decimal("100.00"))
        self.assertEqual(revenue.data["completed_bookings"], 2)

        stats = self.client.get(reverse("booking-statistics"))
        self.assertEqual(stats.data["total_revenue"], Decimal("200.00"))
        popular = self.client.get(reverse("booking-popular-services"))
        self.assertEqual(popular.data[0]["booking_count"], 2)

    def test_model_rejects_negative_price_and_non_positive_interval(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(
                client=self.client_user, service=self.service, date=self.day,
                start_time=time(11), end_time=time(10), total_price=Decimal("1.00"),
            )


@skipUnless(connection.vendor == "postgresql", "select_for_update concurrency requires PostgreSQL")
class ConcurrentBookingTests(TransactionTestCase):
    def setUp(self):
        self.client_user = Client.objects.create_user(
            username="concurrent-client", email="concurrent@example.com",
            password="Strong-Password-932!xyz",
        )
        Client.objects.create_user(
            username="concurrent-pro", email="concurrent-pro@example.com",
            password="Strong-Password-932!xyz", role=Client.Role.COSMETOLOGIST,
        )
        self.service = Service.objects.create(
            name="Concurrent service", description="", cost=Decimal("80.00"),
            duration_minutes=60,
        )
        self.day = future_date()
        Schedule.objects.create(
            weekday=self.day.weekday(), start_time=time(9), end_time=time(17),
        )

    def test_only_one_simultaneous_request_can_claim_the_same_time(self):
        barrier = Barrier(2)
        client_id = self.client_user.pk
        service_id = self.service.pk
        booking_date = self.day.isoformat()

        def attempt_booking():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                serializer = BookingSerializer(data={
                    "service": service_id,
                    "date": booking_date,
                    "start_time": "10:00",
                    "contact_method": "telegram",
                    "contact_value": "demo_client",
                })
                serializer.is_valid(raise_exception=True)
                serializer.save(client=Client.objects.get(pk=client_id))
                return "created"
            except serializers.ValidationError:
                return "conflict"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(lambda _: attempt_booking(), range(2)))

        self.assertCountEqual(outcomes, ["created", "conflict"])
        self.assertEqual(Booking.objects.filter(date=self.day).count(), 1)
