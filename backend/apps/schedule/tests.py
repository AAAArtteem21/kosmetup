from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch

from apps.bookings.models import Booking
from apps.services.models import Service
from apps.users.models import Client
from .models import Schedule, ScheduleException
from .serializers import ScheduleSerializer, ScheduleExceptionSerializer


def next_weekday(weekday):
    today = date.today()
    return today + timedelta(days=((weekday - today.weekday()) % 7) + 1)


class ScheduleApiTests(APITestCase):
    def setUp(self):
        self.client_user = Client.objects.create_user(
            username="schedule-client", email="schedule-client@example.com",
            password="Strong-Password-932!xyz",
        )
        self.cosmetologist = Client.objects.create_user(
            username="schedule-pro", email="schedule-pro@example.com",
            password="Strong-Password-932!xyz", role=Client.Role.COSMETOLOGIST,
        )

    def test_working_intervals_reject_overlap_and_allow_adjacent_ranges(self):
        Schedule.objects.create(weekday=1, start_time=time(9), end_time=time(12))
        overlap = ScheduleSerializer(data={
            "weekday": 1, "start_time": "11:00", "end_time": "13:00",
        })
        self.assertFalse(overlap.is_valid())

        adjacent = ScheduleSerializer(data={
            "weekday": 1, "start_time": "12:00", "end_time": "13:00",
        })
        self.assertTrue(adjacent.is_valid(), adjacent.errors)

    def test_exception_serializer_enforces_days_off_and_future_dates(self):
        day_off_with_hours = ScheduleExceptionSerializer(data={
            "date": next_weekday(0).isoformat(), "is_day_off": True,
            "start_time": "09:00", "end_time": "10:00",
        })
        self.assertFalse(day_off_with_hours.is_valid())

        past = ScheduleExceptionSerializer(data={
            "date": (date.today() - timedelta(days=1)).isoformat(),
            "is_day_off": True,
        })
        self.assertFalse(past.is_valid())

        working_day = ScheduleExceptionSerializer(data={
            "date": next_weekday(0).isoformat(), "is_day_off": False,
            "start_time": "09:00", "end_time": "12:00",
        })
        self.assertTrue(working_day.is_valid(), working_day.errors)

    def test_cosmetologist_can_manage_exceptions_and_client_sees_future_only(self):
        future = ScheduleException.objects.create(
            date=next_weekday(2), is_day_off=True, reason="Holiday",
        )
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.get(reverse("schedule-exception-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(str(future.pk), response.data[0]["id"])

    def test_cosmetologist_can_manage_weekly_hours_and_clients_only_see_active_hours(self):
        self.client.force_authenticate(self.client_user)
        denied = self.client.post(reverse("schedule-list"), {
            "weekday": 1, "start_time": "09:00", "end_time": "12:00",
        }, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.cosmetologist)
        created = self.client.post(reverse("schedule-list"), {
            "weekday": 1, "start_time": "09:00", "end_time": "12:00",
        }, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)

        self.client.force_authenticate(self.client_user)
        visible = self.client.get(reverse("schedule-list"))
        self.assertEqual(visible.status_code, status.HTTP_200_OK)
        self.assertEqual(len(visible.data), 1)

        self.client.force_authenticate(self.cosmetologist)
        disabled = self.client.delete(
            reverse("schedule-detail", args=[created.data["id"]])
        )
        self.assertEqual(disabled.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Schedule.objects.get(pk=created.data["id"]).is_active)

        self.client.force_authenticate(self.client_user)
        self.assertEqual(self.client.get(reverse("schedule-list")).data, [])


class AvailabilityApiTests(APITestCase):
    def setUp(self):
        self.user = Client.objects.create_user(
            username="availability-client", email="availability@example.com",
            password="Strong-Password-932!xyz",
        )
        self.service = Service.objects.create(
            name="Treatment", description="", price_min=Decimal("50.00"), price_max=Decimal("50.00"),
            duration_minutes=60,
        )
        self.day = next_weekday(0)
        Schedule.objects.create(
            weekday=self.day.weekday(), start_time=time(9), end_time=time(11),
        )
        self.client.force_authenticate(self.user)

    def get_slots(self):
        return self.client.get(reverse("availability"), {
            "date": self.day.isoformat(), "service": str(self.service.pk),
        })

    def test_slots_use_service_duration_and_exclude_booking_conflicts(self):
        other = Client.objects.create_user(
            username="other-client", email="other@example.com",
            password="Strong-Password-932!xyz",
        )
        Booking.objects.create(
            client=other, service=self.service, date=self.day,
            start_time=time(9), end_time=time(10),
            total_price=self.service.price_min,
        )

        response = self.get_slots()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["slots"], ["10:00"])

    def test_cancelled_bookings_do_not_block_slots(self):
        other = Client.objects.create_user(
            username="cancelled-client", email="cancelled@example.com",
            password="Strong-Password-932!xyz",
        )
        Booking.objects.create(
            client=other, service=self.service, date=self.day,
            start_time=time(9), end_time=time(10),
            status=Booking.Status.CANCELLED, total_price=self.service.price_min,
        )
        self.assertEqual(self.get_slots().data["slots"], ["09:00", "09:30", "10:00"])

    def test_day_off_and_inactive_service_return_validation_error(self):
        ScheduleException.objects.create(date=self.day, is_day_off=True)
        self.assertEqual(self.get_slots().data["slots"], [])

        self.service.is_active = False
        self.service.save(update_fields=["is_active"])
        response = self.get_slots()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_and_past_dates_are_rejected(self):
        response = self.client.get(reverse("availability"), {
            "service": str(self.service.pk),
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.get(reverse("availability"), {
            "date": (date.today() - timedelta(days=1)).isoformat(),
            "service": str(self.service.pk),
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_slots_in_the_past_are_filtered_out_for_today(self):
        today = timezone.localdate()
        Schedule.objects.filter(weekday=today.weekday()).delete()
        Schedule.objects.create(
            weekday=today.weekday(), start_time=time(9), end_time=time(11),
        )
        mocked_now = datetime.combine(
            today, time(9, 30), tzinfo=timezone.get_current_timezone(),
        )
        with patch("apps.schedule.views.timezone.localtime", return_value=mocked_now):
            response = self.client.get(reverse("availability"), {
                "date": today.isoformat(), "service": str(self.service.pk),
            })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["slots"], ["10:00"])
