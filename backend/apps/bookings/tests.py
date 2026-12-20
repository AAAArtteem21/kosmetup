from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.db import IntegrityError, connection, connections, transaction
from django.db import close_old_connections
from django.test import override_settings
from django.urls import reverse
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.test import APITestCase

from apps.gift_certificates.models import GiftCertificateOrder
from apps.notifications.models import Notification
from apps.services.models import Service
from apps.users.models import Client
from apps.schedule.models import Schedule
from .serializers import BookingSerializer
from .models import Booking, Expense, WaitlistEntry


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
            name="Facial", description="", price_min=Decimal("80.00"), price_max=Decimal("80.00"),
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
            Notification.objects.get(
                booking=booking,
                notification_type=Notification.NotificationType.BOOKING_CREATED,
            ).message,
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
        completed_booking = Booking.objects.get(pk=booking_id)
        self.assertEqual(completed_booking.status, Booking.Status.COMPLETED)
        self.assertEqual(completed_booking.completed_on, date.today())

        # A visit completed today belongs to today's analytics even if its
        # scheduled date crosses into the next month.
        today = date.today()
        params = {"date_from": today.isoformat(), "date_to": today.isoformat()}
        stats = self.client.get(reverse("booking-statistics"), params)
        revenue = self.client.get(reverse("booking-revenue"), params)
        self.assertEqual(stats.data["total_bookings"], 1)
        self.assertEqual(stats.data["total_clients"], 1)
        self.assertEqual(stats.data["completed_bookings"], 1)
        self.assertEqual(revenue.data["total_revenue"], Decimal("80.00"))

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
            name="Short treatment", description="", price_min=Decimal("40.00"), price_max=Decimal("40.00"),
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
            start_time=time(10), end_time=time(11), total_price=self.service.price_min,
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

    def test_profit_includes_service_material_costs_and_logged_expenses(self):
        self.service.material_cost = Decimal("12.50")
        self.service.save(update_fields=["material_cost"])
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            created = self.create_booking()
        booking = Booking.objects.get(pk=created.data["id"])
        self.assertEqual(booking.material_cost, Decimal("12.50"))

        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.bookings.views.send_notification.delay"):
            self.client.post(reverse("booking-confirm", args=[booking.pk]))
        self.client.post(reverse("booking-complete", args=[booking.pk]))
        Expense.objects.create(
            date=date.today(), amount=Decimal("5.00"),
            category=Expense.Category.RENT, description="Room",
        )

        response = self.client.get(reverse("booking-revenue"), {
            "date_from": date.today().isoformat(),
            "date_to": date.today().isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_revenue"], Decimal("80.00"))
        self.assertEqual(response.data["procedure_costs"], Decimal("12.50"))
        self.assertEqual(response.data["total_expenses"], Decimal("5.00"))
        self.assertEqual(response.data["net_profit"], Decimal("62.50"))

    def test_rescheduling_notifies_client_and_waitlist_for_the_released_slot(self):
        another_client = Client.objects.create_user(
            username="waitlist-client", email="waitlist@example.com",
            password="Strong-Password-932!xyz",
        )
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            created = self.create_booking()
        WaitlistEntry.objects.create(
            client=another_client, service=self.service, date=self.day,
        )

        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.bookings.views.send_notification.delay"):
            response = self.client.patch(
                reverse("booking-detail", args=[created.data["id"]]),
                {"start_time": "12:00"}, format="json",
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        booking = Booking.objects.get(pk=created.data["id"])
        self.assertEqual(booking.start_time, time(12))
        self.assertTrue(Notification.objects.filter(
            booking=booking,
            notification_type=Notification.NotificationType.BOOKING_RESCHEDULED,
        ).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=another_client,
            booking=booking,
            notification_type=Notification.NotificationType.WAITLIST_OPENING,
        ).exists())
        self.assertIsNotNone(WaitlistEntry.objects.get(client=another_client).notified_at)

    def test_completed_visit_notes_aftercare_and_followup_date_are_private_and_sendable(self):
        booking = Booking.objects.create(
            client=self.client_user, service=self.service, date=self.day,
            start_time=time(10), end_time=time(11),
            status=Booking.Status.COMPLETED, completed_on=date.today(),
            total_price=self.service.price_min,
        )
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.patch(
            reverse("booking-visit-notes", args=[booking.pk]),
            {
                "cosmetologist_notes": "Кожа спокойная",
                "aftercare_instructions": "Мягкий уход",
                "next_visit_date": (date.today() + timedelta(days=30)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["cosmetologist_notes"], "Кожа спокойная")
        self.assertEqual(response.data["aftercare_instructions"], "Мягкий уход")
        self.assertEqual(
            response.data["next_visit_date"],
            (date.today() + timedelta(days=30)).isoformat(),
        )

        self.client.force_authenticate(self.client_user)
        client_response = self.client.get(reverse("booking-detail", args=[booking.pk]))
        self.assertNotIn("cosmetologist_notes", client_response.data)
        self.assertNotIn("material_cost", client_response.data)
        self.assertEqual(client_response.data["aftercare_instructions"], "Мягкий уход")
        self.assertEqual(
            client_response.data["next_visit_date"],
            (date.today() + timedelta(days=30)).isoformat(),
        )

        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.bookings.views.send_notification.delay"):
            sent = self.client.post(reverse("booking-send-aftercare", args=[booking.pk]))
        self.assertEqual(sent.status_code, status.HTTP_202_ACCEPTED)
        self.assertTrue(Notification.objects.filter(
            booking=booking,
            recipient=self.client_user,
            notification_type=Notification.NotificationType.AFTERCARE,
            message__contains="Мягкий уход",
        ).exists())

    def test_schedule_export_is_staff_only_and_respects_date_range(self):
        self.client_user.first_name = "=1+1"
        self.client_user.save(update_fields=["first_name"])
        included = Booking.objects.create(
            client=self.client_user, service=self.service, date=self.day,
            start_time=time(10), end_time=time(11), total_price=self.service.price_min,
        )
        Booking.objects.create(
            client=self.client_user, service=self.service,
            date=self.day + timedelta(days=1), start_time=time(10),
            end_time=time(11), total_price=self.service.price_min,
        )
        Booking.objects.create(
            client=self.client_user, service=self.service, date=self.day,
            start_time=time(12), end_time=time(13),
            status=Booking.Status.CANCELLED, total_price=self.service.price_min,
        )
        self.client.force_authenticate(self.client_user)
        denied = self.client.get(reverse("booking-export-schedule"), {
            "date_from": self.day.isoformat(), "date_to": self.day.isoformat(),
        })
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.cosmetologist)
        response = self.client.get(reverse("booking-export-schedule"), {
            "date_from": self.day.isoformat(), "date_to": self.day.isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", response["Content-Type"])
        csv_content = response.content.decode("utf-8-sig")
        self.assertIn("'=1+1", csv_content)
        self.assertIn(self.service.name, csv_content)
        self.assertIn(included.date.isoformat(), csv_content)
        self.assertNotIn("Отменена", csv_content)
        self.assertNotIn(
            (self.day + timedelta(days=1)).isoformat(),
            csv_content,
        )

    def test_expenses_are_staff_only_filterable_and_editable(self):
        self.client.force_authenticate(self.cosmetologist)
        first = self.client.post(reverse("expense-list"), {
            "date": self.day.isoformat(),
            "amount": "25.50",
            "category": Expense.Category.RENT,
            "description": "Studio rent",
        }, format="json")
        second = self.client.post(reverse("expense-list"), {
            "date": (self.day + timedelta(days=1)).isoformat(),
            "amount": "12.00",
            "category": Expense.Category.MATERIALS,
        }, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED, first.data)
        self.assertEqual(second.status_code, status.HTTP_201_CREATED, second.data)

        filtered = self.client.get(reverse("expense-list"), {
            "date_from": self.day.isoformat(),
            "date_to": self.day.isoformat(),
        })
        self.assertEqual(filtered.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in filtered.data], [first.data["id"]])

        updated = self.client.patch(
            reverse("expense-detail", args=[first.data["id"]]),
            {"amount": "30.00"},
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK, updated.data)
        self.assertEqual(updated.data["amount"], "30.00")

        self.client.force_authenticate(self.client_user)
        denied = self.client.get(reverse("expense-list"))
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

    def test_waitlist_is_client_scoped_and_rejects_past_dates(self):
        another_client = Client.objects.create_user(
            username="waitlist-owner",
            email="waitlist-owner@example.com",
            password="Strong-Password-932!xyz",
        )
        self.client.force_authenticate(self.client_user)
        created = self.client.post(reverse("waitlist-list"), {
            "service": str(self.service.pk),
            "date": self.day.isoformat(),
        }, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)

        rejected = self.client.post(reverse("waitlist-list"), {
            "service": str(self.service.pk),
            "date": (date.today() - timedelta(days=1)).isoformat(),
        }, format="json")
        self.assertEqual(rejected.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(another_client)
        self.assertEqual(self.client.get(reverse("waitlist-list")).data, [])
        hidden = self.client.delete(
            reverse("waitlist-detail", args=[created.data["id"]])
        )
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)

    def test_statistics_revenue_and_popularity_share_the_requested_date_range(self):
        today = date.today()
        month_start = today.replace(day=1)
        for booking_date, amount, booking_status, start_hour in (
            (today, Decimal("80.00"), Booking.Status.COMPLETED, 10),
            (today, Decimal("120.00"), Booking.Status.COMPLETED, 12),
            (month_start - timedelta(days=1), Decimal("400.00"), Booking.Status.COMPLETED, 10),
            (today, Decimal("50.00"), Booking.Status.CANCELLED, 14),
        ):
            Booking.objects.create(
                client=self.client_user,
                service=self.service,
                date=booking_date,
                start_time=time(start_hour),
                end_time=time(start_hour + 1),
                status=booking_status,
                total_price=amount,
            )

        self.client.force_authenticate(self.cosmetologist)
        params = {"date_from": month_start.isoformat(), "date_to": today.isoformat()}
        statistics = self.client.get(reverse("booking-statistics"), params)
        revenue = self.client.get(reverse("booking-revenue"), params)
        popular = self.client.get(reverse("booking-popular-services"), params)

        self.assertEqual(statistics.status_code, status.HTTP_200_OK)
        self.assertEqual(statistics.data["total_bookings"], 3)
        self.assertEqual(statistics.data["completed_bookings"], 2)
        self.assertEqual(statistics.data["total_revenue"], Decimal("200.00"))
        self.assertEqual(revenue.data["total_revenue"], Decimal("200.00"))
        self.assertEqual(revenue.data["average_check"], Decimal("100.00"))
        self.assertEqual(revenue.data["completed_bookings"], 2)
        self.assertEqual(popular.data[0]["booking_count"], 2)

    def test_revenue_chart_returns_period_buckets_and_omits_unfinished_bookings(self):
        today = date.today()
        Booking.objects.create(
            client=self.client_user, service=self.service, date=today,
            start_time=time(10), end_time=time(11), status=Booking.Status.COMPLETED,
            total_price=Decimal("80.00"),
        )
        Booking.objects.create(
            client=self.client_user, service=self.service, date=today,
            start_time=time(12), end_time=time(13), status=Booking.Status.PENDING,
            total_price=Decimal("80.00"),
        )
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.get(reverse("booking-revenue-chart"), {
            "date_from": today.isoformat(), "date_to": today.isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["values"], [Decimal("80.00")])
        self.assertEqual(len(response.data["labels"]), 1)

        three_months_ago = today.replace(day=1) - timedelta(days=90)
        monthly = self.client.get(reverse("booking-revenue-chart"), {
            "date_from": three_months_ago.isoformat(), "date_to": today.isoformat(),
        })
        self.assertEqual(monthly.status_code, status.HTTP_200_OK, monthly.data)
        self.assertEqual(len(monthly.data["labels"]), 4)
        self.assertEqual(monthly.data["values"][-1], Decimal("80.00"))

    def test_staff_booking_list_filters_by_status_service_date_and_search(self):
        other_client = Client.objects.create_user(
            username="searchable-client", email="searchable@example.com",
            password="Strong-Password-932!xyz", first_name="Мария",
        )
        other_service = Service.objects.create(
            name="Massage", description="", price_min=Decimal("120.00"), price_max=Decimal("120.00"),
            duration_minutes=60,
        )
        first = Booking.objects.create(
            client=self.client_user, service=self.service, date=self.day,
            start_time=time(10), end_time=time(11), total_price=Decimal("80.00"),
            status=Booking.Status.CONFIRMED, contact_method="telegram",
            contact_value="@booking_contact",
        )
        second = Booking.objects.create(
            client=other_client, service=other_service,
            date=self.day + timedelta(days=2), start_time=time(12),
            end_time=time(13), total_price=Decimal("120.00"),
            status=Booking.Status.PENDING, contact_method="instagram",
            contact_value="@instagram_client",
        )
        self.client.force_authenticate(self.cosmetologist)
        url = reverse("booking-list")

        confirmed = self.client.get(url, {"status": "confirmed"})
        self.assertEqual([str(item["id"]) for item in confirmed.data], [str(first.pk)])
        by_service = self.client.get(url, {"service": str(other_service.pk)})
        self.assertEqual([str(item["id"]) for item in by_service.data], [str(second.pk)])
        by_date = self.client.get(url, {
            "date_from": self.day.isoformat(), "date_to": self.day.isoformat(),
        })
        self.assertEqual([str(item["id"]) for item in by_date.data], [str(first.pk)])
        for search, expected in (
            ("searchable", second.pk),
            ("Massage", second.pk),
            ("@booking_contact", first.pk),
            ("Мария", second.pk),
        ):
            found = self.client.get(url, {"search": search})
            self.assertEqual(found.status_code, status.HTTP_200_OK, found.data)
            self.assertEqual([str(item["id"]) for item in found.data], [str(expected)])

        self.assertEqual(
            self.client.get(url, {"status": "unknown"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.get(url, {"date_from": "not-a-date"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.get(url, {"date_from": self.day.isoformat(), "date_to": date.today().isoformat()}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_new_booking_notifies_assigned_cosmetologist_with_client_contact(self):
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            created = self.create_booking()
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        staff_notification = Notification.objects.get(
            booking_id=created.data["id"],
            notification_type=Notification.NotificationType.NEW_BOOKING_FOR_STAFF,
        )
        self.assertEqual(staff_notification.recipient, self.cosmetologist)
        self.assertIn(self.client_user.username, staff_notification.message)
        self.assertIn("telegram", staff_notification.message)

    @override_settings(CANCELLATION_HOURS_BEFORE=24)
    def test_client_cancellation_enforces_started_visit_and_cutoff_window(self):
        fixed_now = timezone.make_aware(datetime(2030, 5, 10, 10, 0))
        booking_day = date(2030, 5, 10)
        started = Booking.objects.create(
            client=self.client_user, service=self.service, date=booking_day,
            start_time=time(9), end_time=time(10), total_price=Decimal("80.00"),
        )
        too_soon = Booking.objects.create(
            client=self.client_user, service=self.service, date=booking_day,
            start_time=time(11), end_time=time(12), total_price=Decimal("80.00"),
        )
        allowed = Booking.objects.create(
            client=self.client_user, service=self.service,
            date=booking_day + timedelta(days=1), start_time=time(11),
            end_time=time(12), total_price=Decimal("80.00"),
        )
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.timezone.now", return_value=fixed_now), \
             patch("apps.bookings.views.send_notification.delay"):
            self.assertEqual(
                self.client.post(reverse("booking-cancel", args=[started.pk])).status_code,
                status.HTTP_400_BAD_REQUEST,
            )
            self.assertEqual(
                self.client.post(reverse("booking-cancel", args=[too_soon.pk])).status_code,
                status.HTTP_400_BAD_REQUEST,
            )
            cancelled = self.client.post(reverse("booking-cancel", args=[allowed.pk]))
            self.assertEqual(cancelled.status_code, status.HTTP_204_NO_CONTENT)
        started.refresh_from_db()
        too_soon.refresh_from_db()
        allowed.refresh_from_db()
        self.assertEqual(started.status, Booking.Status.PENDING)
        self.assertEqual(too_soon.status, Booking.Status.PENDING)
        self.assertEqual(allowed.status, Booking.Status.CANCELLED)

        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.bookings.views.timezone.now", return_value=fixed_now), \
             patch("apps.bookings.views.send_notification.delay"):
            staff_cancel = self.client.post(reverse("booking-cancel", args=[too_soon.pk]))
        self.assertEqual(staff_cancel.status_code, status.HTTP_204_NO_CONTENT)

    def test_booking_update_recalculates_certificate_discount_for_new_service(self):
        cheaper = Service.objects.create(
            name="Express care", description="", price_min=Decimal("20.00"), price_max=Decimal("20.00"),
            duration_minutes=30,
        )
        original_service = Service.objects.create(
            name="Premium care", description="", price_min=Decimal("800.00"), price_max=Decimal("800.00"),
            duration_minutes=60,
        )
        certificate = GiftCertificateOrder.objects.create(
            buyer=self.client_user, amount=Decimal("500.00"),
            recipient_name="Recipient", recipient_email=self.client_user.email,
            status=GiftCertificateOrder.Status.ISSUED, code="ZAK-ABCDEF1234",
        )
        booking = Booking.objects.create(
            client=self.client_user, service=original_service, date=self.day,
            start_time=time(10), end_time=time(11),
            total_price=Decimal("800.00"), certificate=certificate,
            certificate_amount=Decimal("500.00"),
        )
        self.client.force_authenticate(self.cosmetologist)
        with patch("apps.bookings.views.send_notification.delay"):
            response = self.client.patch(
                reverse("booking-detail", args=[booking.pk]),
                {"service": str(cheaper.pk)}, format="json",
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        booking.refresh_from_db()
        self.assertEqual(booking.total_price, Decimal("20.00"))
        self.assertEqual(booking.certificate_amount, Decimal("20.00"))
        self.assertEqual(response.data["amount_due"], "0.00")

    def test_model_rejects_negative_price_and_non_positive_interval(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(
                client=self.client_user, service=self.service, date=self.day,
                start_time=time(11), end_time=time(10), total_price=Decimal("1.00"),
            )


    def test_booking_snapshots_price_range_and_unit_from_service(self):
        ranged_service = Service.objects.create(
            name="Ranged care", description="", price_min=Decimal("60.00"),
            price_max=Decimal("100.00"), price_unit="за 1 мл",
            duration_minutes=60,
        )
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            response = self.create_booking(service=ranged_service)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["total_price"], "60.00")
        self.assertEqual(response.data["price_max"], "100.00")
        self.assertEqual(response.data["price_unit"], "за 1 мл")
        booking = Booking.objects.get(pk=response.data["id"])
        self.assertEqual(booking.total_price, Decimal("60.00"))
        self.assertEqual(booking.price_max, Decimal("100.00"))
        self.assertEqual(booking.price_unit, "за 1 мл")

    def test_completed_visit_financials_drive_profit_reports(self):
        self.client.force_authenticate(self.client_user)
        with patch("apps.bookings.views.send_notification.delay"):
            created = self.create_booking()
        booking_id = created.data["id"]
        financials_url = reverse("booking-financials", args=[booking_id])

        # Financials are unavailable before the visit is completed.
        self.client.force_authenticate(self.cosmetologist)
        early = self.client.patch(financials_url, {"amount_received": "90.00"}, format="json")
        self.assertEqual(early.status_code, status.HTTP_400_BAD_REQUEST)

        with patch("apps.bookings.views.send_notification.delay"):
            self.client.post(reverse("booking-confirm", args=[booking_id]))
        self.client.post(reverse("booking-complete", args=[booking_id]))

        invalid = self.client.patch(financials_url, {"amount_received": "-1.00"}, format="json")
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        empty = self.client.patch(financials_url, {}, format="json")
        self.assertEqual(empty.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.patch(
            financials_url,
            {"amount_received": "90.00", "amount_spent": "20.00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["amount_received"], "90.00")
        self.assertEqual(response.data["amount_spent"], "20.00")
        self.assertEqual(response.data["profit"], "70.00")

        today = date.today().isoformat()
        params = {"date_from": today, "date_to": today}
        Expense.objects.create(
            date=date.today(), amount=Decimal("5.00"),
            category=Expense.Category.RENT, description="Room",
        )
        revenue = self.client.get(reverse("booking-revenue"), params)
        self.assertEqual(revenue.data["total_revenue"], Decimal("90.00"))
        self.assertEqual(revenue.data["procedure_costs"], Decimal("20.00"))
        self.assertEqual(revenue.data["total_expenses"], Decimal("5.00"))
        self.assertEqual(revenue.data["net_profit"], Decimal("65.00"))
        self.assertEqual(revenue.data["average_check"], Decimal("90.00"))

        profit = self.client.get(reverse("booking-profit"), params)
        self.assertEqual(profit.status_code, status.HTTP_200_OK)
        self.assertEqual(profit.data["net_profit"], Decimal("65.00"))
        self.assertEqual(profit.data["date_from"], today)
        self.assertEqual(profit.data["date_to"], today)

        chart = self.client.get(reverse("booking-revenue-chart"), params)
        self.assertEqual(chart.status_code, status.HTTP_200_OK)
        self.assertEqual(chart.data["values"], [Decimal("90.00")])

        stats = self.client.get(reverse("booking-statistics"), params)
        self.assertEqual(stats.data["net_profit"], Decimal("65.00"))
        self.assertEqual(stats.data["procedure_costs"], Decimal("20.00"))

        # Updating only one field preserves the other, and clients cannot write or read financials.
        only_received = self.client.patch(
            financials_url, {"amount_received": "85.00"}, format="json"
        )
        self.assertEqual(only_received.data["amount_spent"], "20.00")
        self.assertEqual(only_received.data["profit"], "65.00")

        self.client.force_authenticate(self.client_user)
        denied = self.client.patch(financials_url, {"amount_received": "1.00"}, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)
        detail = self.client.get(reverse("booking-detail", args=[booking_id]))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        for field in ("amount_received", "amount_spent", "profit", "material_cost"):
            self.assertNotIn(field, detail.data)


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
            name="Concurrent service", description="", price_min=Decimal("80.00"), price_max=Decimal("80.00"),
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

    def test_two_concurrent_reschedules_cannot_claim_the_same_slot(self):
        client = Client.objects.get(username="concurrent-client")
        first = Booking.objects.create(
            client=client,
            service=self.service,
            date=self.day,
            start_time=time(10),
            end_time=time(11),
            total_price=Decimal("80.00"),
            status=Booking.Status.PENDING,
        )
        second = Booking.objects.create(
            client=client,
            service=self.service,
            date=self.day,
            start_time=time(12),
            end_time=time(13),
            total_price=Decimal("80.00"),
            status=Booking.Status.PENDING,
        )
        barrier = Barrier(2)
        booking_date = self.day.isoformat()

        def attempt_reschedule(booking_id):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                instance = Booking.objects.get(pk=booking_id)
                serializer = BookingSerializer(
                    instance=instance,
                    data={"date": booking_date, "start_time": "14:00"},
                    partial=True,
                )
                serializer.is_valid(raise_exception=True)
                serializer.save()
                return "updated"
            except serializers.ValidationError:
                return "conflict"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(attempt_reschedule, [first.pk, second.pk]))

        self.assertCountEqual(outcomes, ["updated", "conflict"])
        self.assertEqual(
            Booking.objects.filter(
                date=self.day,
                start_time=time(14),
                end_time=time(15),
            ).count(),
            1,
        )
