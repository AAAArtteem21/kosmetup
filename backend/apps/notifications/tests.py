from datetime import date, datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch

from celery.exceptions import Retry
from django.urls import reverse
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.bookings.models import Booking
from apps.services.models import Service
from apps.users.models import Client
from .models import Notification
from .tasks import create_booking_reminders, send_notification, send_telegram_message


class NotificationApiTests(APITestCase):
    def setUp(self):
        self.owner = Client.objects.create_user(
            username="notification-owner", email="owner@example.com",
            password="Strong-Password-932!xyz",
        )
        self.other = Client.objects.create_user(
            username="notification-other", email="other@example.com",
            password="Strong-Password-932!xyz",
        )
        service = Service.objects.create(
            name="Treatment", description="", price_min=Decimal("20.00"), price_max=Decimal("20.00"),
            duration_minutes=30,
        )
        self.booking = Booking.objects.create(
            client=self.owner, service=service, date=date.today() + timedelta(days=3),
            start_time=time(10), end_time=time(10, 30), total_price=service.price_min,
        )
        self.notification = Notification.objects.create(
            recipient=self.owner, booking=self.booking,
            notification_type=Notification.NotificationType.BOOKING_CREATED,
            message="Created",
        )

    def test_users_only_list_and_mark_their_own_notifications_read(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(reverse("notification-list")).data, [])
        response = self.client.post(
            reverse("notification-mark-read", args=[self.notification.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(Notification.objects.get(pk=self.notification.pk).is_read)

        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("notification-mark-read", args=[self.notification.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(Notification.objects.get(pk=self.notification.pk).is_read)

    def test_mark_all_read_updates_only_own_unread_notifications(self):
        second = Notification.objects.create(
            recipient=self.owner, booking=self.booking,
            notification_type=Notification.NotificationType.BOOKING_CONFIRMED,
            message="Second",
        )
        other_notification = Notification.objects.create(
            recipient=self.other, booking=self.booking,
            notification_type=Notification.NotificationType.BOOKING_CONFIRMED,
            message="Other",
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(reverse("notification-mark-all-read"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated"], 2)
        self.notification.refresh_from_db()
        second.refresh_from_db()
        other_notification.refresh_from_db()
        self.assertTrue(self.notification.is_read)
        self.assertTrue(second.is_read)
        self.assertFalse(other_notification.is_read)


class NotificationTaskTests(TestCase):
    def setUp(self):
        self.client_user = Client.objects.create_user(
            username="task-client", email="task@example.com",
            password="Strong-Password-932!xyz",
        )
        service = Service.objects.create(
            name="Treatment", description="", price_min=Decimal("20.00"), price_max=Decimal("20.00"),
            duration_minutes=30,
        )
        self.booking = Booking.objects.create(
            client=self.client_user, service=service,
            date=date.today() + timedelta(days=1), start_time=time(10),
            end_time=time(10, 30), total_price=service.price_min,
            status=Booking.Status.CONFIRMED,
        )
        self.notification = Notification.objects.create(
            recipient=self.client_user, booking=self.booking,
            notification_type=Notification.NotificationType.BOOKING_CREATED,
            message="Your appointment is booked.",
        )

    def test_send_task_marks_notification_sent_and_is_idempotent(self):
        with patch("apps.notifications.tasks.send_mail", return_value=1) as mail:
            result = send_notification.run(str(self.notification.pk))
        self.assertEqual(result, "Notification sent successfully")
        sent = Notification.objects.get(pk=self.notification.pk)
        self.assertEqual(sent.status, Notification.Status.SENT)
        self.assertEqual(sent.attempts, 1)
        self.assertIsNotNone(sent.sent_at)
        mail.assert_called_once()
        self.assertEqual(
            mail.call_args.kwargs["subject"],
            "Zakolyuka \u2014 \u0443\u0432\u0435\u0434\u043e\u043c\u043b\u0435\u043d\u0438\u0435 \u043e \u0437\u0430\u043f\u0438\u0441\u0438",
        )

        self.assertEqual(send_notification.run(str(self.notification.pk)), "Already sent")

    @override_settings(TELEGRAM_BOT_TOKEN="test-bot-token")
    def test_send_task_posts_to_telegram_when_chat_id_is_configured(self):
        self.client_user.telegram_chat_id = "123456789"
        self.client_user.save(update_fields=["telegram_chat_id"])
        with patch("apps.notifications.tasks.send_mail", return_value=1), \
             patch("apps.notifications.tasks.send_telegram_message") as telegram:
            result = send_notification.run(str(self.notification.pk))
        self.assertEqual(result, "Notification sent successfully")
        telegram.assert_called_once_with("123456789", "Your appointment is booked.")

    @override_settings(TELEGRAM_BOT_TOKEN="")
    def test_send_task_skips_telegram_without_bot_token(self):
        self.client_user.telegram_chat_id = "123456789"
        self.client_user.save(update_fields=["telegram_chat_id"])
        with patch("apps.notifications.tasks.send_mail", return_value=1), \
             patch("apps.notifications.tasks.send_telegram_message") as telegram:
            result = send_notification.run(str(self.notification.pk))
        self.assertEqual(result, "Notification sent successfully")
        telegram.assert_not_called()

    @override_settings(TELEGRAM_BOT_TOKEN="test-bot-token")
    def test_telegram_failure_does_not_prevent_email_success(self):
        self.client_user.telegram_chat_id = "123456789"
        self.client_user.save(update_fields=["telegram_chat_id"])
        with patch("apps.notifications.tasks.send_mail", return_value=1), \
             patch("apps.notifications.tasks.send_telegram_message", side_effect=OSError("tg down")), \
             self.assertLogs("apps.notifications.tasks", level="WARNING") as logs:
            result = send_notification.run(str(self.notification.pk))
        self.assertEqual(result, "Notification sent successfully")
        self.assertTrue(Notification.objects.get(pk=self.notification.pk).status == Notification.Status.SENT)
        self.assertTrue(any("Could not send Telegram notification" in line for line in logs.output))

    @override_settings(TELEGRAM_BOT_TOKEN="test-bot-token")
    def test_send_telegram_message_posts_json_to_bot_api(self):
        class FakeResponse:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return b'{"ok": true}'

        with patch("apps.notifications.tasks.urllib.request.urlopen", return_value=FakeResponse()) as urlopen:
            result = send_telegram_message("987654", "Reminder text")
        self.assertEqual(result, b'{"ok": true}')
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.telegram.org/bottest-bot-token/sendMessage")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.data,
            b'{"chat_id": "987654", "text": "Reminder text"}',
        )
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 10)

    def test_send_failure_records_error_and_requests_retry(self):
        with patch("apps.notifications.tasks.send_mail", side_effect=OSError("mail offline")), \
             patch.object(send_notification, "retry", side_effect=Retry()) as retry:
            with self.assertRaises(Retry):
                send_notification.run(str(self.notification.pk))

        notification = Notification.objects.get(pk=self.notification.pk)
        self.assertEqual(notification.status, Notification.Status.PENDING)
        self.assertEqual(notification.attempts, 1)
        self.assertEqual(notification.last_error, "mail offline")
        retry.assert_called_once()
        self.assertEqual(retry.call_args.kwargs["countdown"], 30)

    def test_send_failure_marks_failed_after_last_attempt(self):
        with patch("apps.notifications.tasks.send_mail", side_effect=OSError("mail offline")), \
             patch.object(send_notification, "retry") as retry:
            send_notification.push_request(retries=4)
            try:
                result = send_notification.run(str(self.notification.pk))
            finally:
                send_notification.pop_request()

        self.assertEqual(result, "Maximum retries exceeded")
        notification = Notification.objects.get(pk=self.notification.pk)
        self.assertEqual(notification.status, Notification.Status.FAILED)
        self.assertEqual(notification.attempts, 1)
        self.assertEqual(notification.last_error, "mail offline")
        retry.assert_not_called()

    def test_reminders_are_created_once_for_bookings_in_24_hour_window(self):
        now = timezone.make_aware(datetime.combine(date.today(), time(8)))
        target = now + timedelta(hours=24)
        self.booking.date = target.date()
        self.booking.start_time = target.time().replace(second=0, microsecond=0)
        self.booking.save(update_fields=["date", "start_time"])

        pending = Booking.objects.create(
            client=self.client_user, service=self.booking.service,
            date=target.date(), start_time=(target + timedelta(minutes=2)).time(),
            end_time=(target + timedelta(minutes=32)).time(), total_price=Decimal("20.00"),
            status=Booking.Status.PENDING,
        )

        with patch("apps.notifications.tasks.timezone.localtime", return_value=now):
            first_result = create_booking_reminders.run()
            second_result = create_booking_reminders.run()

        self.assertEqual(first_result, "Created 1 booking reminders")
        self.assertEqual(second_result, "Created 0 booking reminders")
        self.assertEqual(Notification.objects.filter(
            booking=self.booking,
            notification_type=Notification.NotificationType.BOOKING_REMINDER,
        ).count(), 1)
        reminder = Notification.objects.get(
            booking=self.booking,
            notification_type=Notification.NotificationType.BOOKING_REMINDER,
        )
        self.assertIn(
            "\u041d\u0430\u043f\u043e\u043c\u0438\u043d\u0430\u0435\u043c: \u0437\u0430\u0432\u0442\u0440\u0430 \u0443 \u0432\u0430\u0441 \u0437\u0430\u043f\u0438\u0441\u044c \u043d\u0430 08:00.",
            reminder.message,
        )
        self.assertIn("\u041f\u043e\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u0435 \u0432\u0438\u0437\u0438\u0442", reminder.message)
        self.assertFalse(Notification.objects.filter(
            booking=pending,
            notification_type=Notification.NotificationType.BOOKING_REMINDER,
        ).exists())
