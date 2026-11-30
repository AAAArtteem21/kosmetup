from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.bookings.models import Booking
from apps.gift_certificates.models import GiftCertificateOrder
from apps.notifications.models import Notification
from apps.portfolio.models import PortfolioWork
from apps.schedule.models import Schedule, ScheduleException
from apps.services.models import Service
from apps.users.models import Client


DEMO_PASSWORD = "ZakolyukaDemo2026!"


class Command(BaseCommand):
    help = "Create repeatable demo accounts, services, schedules, bookings and notifications."

    def add_arguments(self, parser):
        parser.add_argument("--confirm", action="store_true", help="Confirm writes to the selected database.")
        parser.add_argument("--reset-passwords", action="store_true", help="Reset demo account passwords.")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["confirm"]:
            raise CommandError("This writes demo rows to the selected database. Re-run with --confirm.")

        accounts = self._accounts(options["reset_passwords"])
        cosmetologist, *clients = accounts
        services = self._services()
        self._weekly_schedule()
        bookings = self._bookings(clients, services)
        self._notifications(bookings)
        self._gift_certificates(clients)
        portfolio_works = self._portfolio_works(clients)

        self.stdout.write(self.style.SUCCESS("Zakolyuka demo data is ready."))
        self.stdout.write(f"Cosmetologist: {cosmetologist.username} / {DEMO_PASSWORD}")
        self.stdout.write(f"Client: {clients[0].username} / {DEMO_PASSWORD}")
        self.stdout.write(f"Additional demo clients: {', '.join(user.username for user in clients[1:])}")
        self.stdout.write(f"Services: {len(services)}; demo bookings available: {len(bookings)}; demo certificate requests: 2; demo portfolio works: {portfolio_works}")

    def _accounts(self, reset_passwords):
        data = [
            ("demo_cosmetologist", "cosmetologist@zakolyuka.local", "\u0410\u043d\u0430\u0441\u0442\u0430\u0441\u0438\u044f", "\u0417\u0430\u0445\u043e\u043b\u044e\u043a\u0430", Client.Role.COSMETOLOGIST),
            ("demo_client", "client@zakolyuka.local", "\u041c\u0430\u0440\u0438\u044f", "\u041a\u043e\u0432\u0430\u043b\u0435\u043d\u043a\u043e", Client.Role.CLIENT),
            ("demo_client_2", "client2@zakolyuka.local", "\u0410\u043d\u0430\u0441\u0442\u0430\u0441\u0438\u044f", "\u041c\u0435\u043b\u044c\u043d\u0438\u043a", Client.Role.CLIENT),
            ("demo_client_3", "client3@zakolyuka.local", "\u0414\u0430\u0440\u044c\u044f", "\u0428\u0435\u0432\u0447\u0435\u043d\u043a\u043e", Client.Role.CLIENT),
            ("demo_client_4", "client4@zakolyuka.local", "\u0415\u043a\u0430\u0442\u0435\u0440\u0438\u043d\u0430", "\u0411\u043e\u043d\u0434\u0430\u0440\u044c", Client.Role.CLIENT),
        ]
        users = []
        for username, email, first_name, last_name, role in data:
            user, created = Client.objects.get_or_create(
                username=username,
                defaults={"email": email, "first_name": first_name, "last_name": last_name},
            )
            changed = False
            if user.role != role:
                user.role = role
                changed = True
            if username == "demo_cosmetologist" and user.first_name != first_name:
                user.first_name = first_name
                changed = True
            demo_care_note = (
                "\u0422\u0435\u0441\u0442\u043e\u0432\u0430\u044f \u0437\u0430\u043c\u0435\u0442\u043a\u0430: \u0447\u0443\u0432\u0441\u0442\u0432\u0438\u0442\u0435\u043b\u044c\u043d\u0430\u044f \u043a\u043e\u0436\u0430; \u043f\u0440\u043e\u0441\u044c\u0431\u0430 \u0443\u0442\u043e\u0447\u043d\u0438\u0442\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u043a\u0430\u0437\u0430\u043d\u0438\u044f \u043f\u0435\u0440\u0435\u0434 \u043f\u0440\u043e\u0446\u0435\u0434\u0443\u0440\u043e\u0439."
                if username == "demo_client"
                else ""
            )
            if demo_care_note and not user.care_notes:
                user.care_notes = demo_care_note
                changed = True
            if created or reset_passwords:
                user.set_password(DEMO_PASSWORD)
                changed = True
            if changed:
                user.save()
            users.append(user)
        return users

    def _services(self):
        data = [
            ("\u0427\u0438\u0441\u0442\u043a\u0430 \u043b\u0438\u0446\u0430", "\u0414\u0435\u043b\u0438\u043a\u0430\u0442\u043d\u043e\u0435 \u043e\u0447\u0438\u0449\u0435\u043d\u0438\u0435 \u0438 \u0443\u0445\u043e\u0434 \u043f\u043e \u0442\u0438\u043f\u0443 \u043a\u043e\u0436\u0438.", "\u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0435 \u0432\u043e\u0441\u043f\u0430\u043b\u0435\u043d\u0438\u044f, \u043e\u0441\u0442\u0440\u044b\u0435 \u0438\u043d\u0444\u0435\u043a\u0446\u0438\u0438 \u043a\u043e\u0436\u0438, \u0441\u0432\u0435\u0436\u0438\u0435 \u043f\u043e\u0432\u0440\u0435\u0436\u0434\u0435\u043d\u0438\u044f.", Decimal("2000.00"), 60),
            ("\u041f\u0438\u043b\u0438\u043d\u0433", "\u041e\u0431\u043d\u043e\u0432\u043b\u044f\u044e\u0449\u0430\u044f \u043f\u0440\u043e\u0446\u0435\u0434\u0443\u0440\u0430 \u0434\u043b\u044f \u0440\u043e\u0432\u043d\u043e\u0433\u043e \u0442\u043e\u043d\u0430 \u043a\u043e\u0436\u0438.", "\u0411\u0435\u0440\u0435\u043c\u0435\u043d\u043d\u043e\u0441\u0442\u044c, \u0430\u043a\u0442\u0438\u0432\u043d\u044b\u0439 \u0433\u0435\u0440\u043f\u0435\u0441, \u043f\u043e\u0432\u0440\u0435\u0436\u0434\u0451\u043d\u043d\u0430\u044f \u043a\u043e\u0436\u0430 \u0438\u043b\u0438 \u043f\u0440\u0438\u0451\u043c \u0438\u0437\u043e\u0442\u0440\u0435\u0442\u0438\u043d\u043e\u0438\u043d\u0430.", Decimal("2500.00"), 45),
            ("\u0423\u0445\u043e\u0434\u043e\u0432\u0430\u044f \u043f\u0440\u043e\u0446\u0435\u0434\u0443\u0440\u0430", "\u0423\u0432\u043b\u0430\u0436\u043d\u0435\u043d\u0438\u0435 \u0438 \u0432\u043e\u0441\u0441\u0442\u0430\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0437\u0430\u0449\u0438\u0442\u043d\u043e\u0433\u043e \u0431\u0430\u0440\u044c\u0435\u0440\u0430.", "\u0418\u043d\u0434\u0438\u0432\u0438\u0434\u0443\u0430\u043b\u044c\u043d\u0430\u044f \u043d\u0435\u043f\u0435\u0440\u0435\u043d\u043e\u0441\u0438\u043c\u043e\u0441\u0442\u044c \u043a\u043e\u043c\u043f\u043e\u043d\u0435\u043d\u0442\u043e\u0432, \u043e\u0442\u043a\u0440\u044b\u0442\u044b\u0435 \u043f\u043e\u0432\u0440\u0435\u0436\u0434\u0435\u043d\u0438\u044f \u043a\u043e\u0436\u0438.", Decimal("3000.00"), 75),
            ("\u041c\u0430\u0441\u0441\u0430\u0436 \u043b\u0438\u0446\u0430", "\u0420\u0430\u0441\u0441\u043b\u0430\u0431\u043b\u044f\u044e\u0449\u0438\u0439 \u043c\u0430\u0441\u0441\u0430\u0436 \u0434\u043b\u044f \u0442\u043e\u043d\u0443\u0441\u0430 \u0438 \u0441\u0438\u044f\u043d\u0438\u044f \u043a\u043e\u0436\u0438.", "\u041e\u0441\u0442\u0440\u044b\u0435 \u0432\u043e\u0441\u043f\u0430\u043b\u0435\u043d\u0438\u044f \u0438 \u0438\u043d\u0444\u0435\u043a\u0446\u0438\u0438 \u043a\u043e\u0436\u0438, \u043d\u0435\u0434\u0430\u0432\u043d\u0438\u0435 \u0438\u043d\u044a\u0435\u043a\u0446\u0438\u0438 \u0438\u043b\u0438 \u043e\u043f\u0435\u0440\u0430\u0446\u0438\u0438.", Decimal("1800.00"), 40),
        ]
        services = []
        for name, description, contraindications, cost, duration in data:
            service, _ = Service.objects.get_or_create(name=name, defaults={
                "description": description, "contraindications": contraindications,
                "cost": cost, "duration_minutes": duration,
            })
            if not service.contraindications:
                service.contraindications = contraindications
                service.save(update_fields=["contraindications", "updated_at"])
            services.append(service)
        return services

    def _weekly_schedule(self):
        for weekday in range(6):
            if not Schedule.objects.filter(weekday=weekday, is_active=True).exists():
                Schedule.objects.create(weekday=weekday, start_time="09:00", end_time="18:00")

    def _find_slot(self, target_date: date, duration_minutes: int, direction: int):
        for offset in range(21):
            candidate_date = target_date + timedelta(days=offset * direction)
            if candidate_date < timezone.localdate() and direction > 0:
                continue
            exception = ScheduleException.objects.filter(date=candidate_date).first()
            if exception:
                if exception.is_day_off:
                    continue
                intervals = [(exception.start_time, exception.end_time)]
            else:
                intervals = list(Schedule.objects.filter(
                    weekday=candidate_date.weekday(), is_active=True
                ).values_list("start_time", "end_time"))
            for start_time, end_time in intervals:
                cursor = datetime.combine(candidate_date, start_time)
                interval_end = datetime.combine(candidate_date, end_time)
                while cursor + timedelta(minutes=duration_minutes) <= interval_end:
                    slot_end = (cursor + timedelta(minutes=duration_minutes)).time()
                    conflicts = Booking.objects.filter(
                        date=candidate_date, start_time__lt=slot_end, end_time__gt=cursor.time()
                    ).exclude(status=Booking.Status.CANCELLED)
                    if not conflicts.exists():
                        return candidate_date, cursor.time(), slot_end
                    cursor += timedelta(minutes=30)
        return None

    def _bookings(self, clients, services):
        today = timezone.localdate()
        specs = [
            (0, 0, 1, Booking.Status.PENDING, 1),
            (1, 1, 2, Booking.Status.CONFIRMED, 1),
            (2, 2, 3, Booking.Status.CONFIRMED, 1),
            (3, 3, -1, Booking.Status.COMPLETED, -1),
            (0, 3, 5, Booking.Status.CANCELLED, 1),
        ]
        bookings = []
        for client_index, service_index, day_offset, status, direction in specs:
            service = services[service_index]
            target_date = today + timedelta(days=day_offset)
            date_range = (
                (target_date, target_date + timedelta(days=7))
                if direction > 0
                else (target_date - timedelta(days=7), target_date)
            )
            existing = Booking.objects.filter(
                client=clients[client_index], service=service, date__range=date_range
            ).order_by("date", "start_time").first()
            if existing:
                if not existing.contact_value:
                    existing.contact_method = Booking.ContactMethod.TELEGRAM
                    existing.contact_value = clients[client_index].username
                    existing.save(update_fields=["contact_method", "contact_value", "updated_at"])
                bookings.append(existing)
                continue

            slot = self._find_slot(target_date, service.duration_minutes, direction)
            if slot is None:
                continue
            booking_date, start_time, end_time = slot
            booking, _ = Booking.objects.get_or_create(
                client=clients[client_index], date=booking_date, start_time=start_time,
                defaults={
                    "service": service,
                    "end_time": end_time,
                    "status": status,
                    "total_price": service.cost,
                    "contact_method": Booking.ContactMethod.TELEGRAM,
                    "contact_value": clients[client_index].username,
                },
            )
            bookings.append(booking)
        return bookings

    def _notifications(self, bookings):
        messages = {
            Booking.Status.CANCELLED: (Notification.NotificationType.BOOKING_CANCELLED, "\u0417\u0430\u043f\u0438\u0441\u044c \u043e\u0442\u043c\u0435\u043d\u0435\u043d\u0430. \u0412\u044b \u043c\u043e\u0436\u0435\u0442\u0435 \u0432\u044b\u0431\u0440\u0430\u0442\u044c \u0434\u0440\u0443\u0433\u043e\u0435 \u0432\u0440\u0435\u043c\u044f \u0432 \u043b\u0438\u0447\u043d\u043e\u043c \u043a\u0430\u0431\u0438\u043d\u0435\u0442\u0435."),
            Booking.Status.CONFIRMED: (Notification.NotificationType.BOOKING_CONFIRMED, "\u0412\u0430\u0448\u0430 \u0437\u0430\u043f\u0438\u0441\u044c \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u0430. \u0411\u0443\u0434\u0435\u043c \u0436\u0434\u0430\u0442\u044c \u0432\u0430\u0441 \u0432 Zakolyuka."),
            Booking.Status.PENDING: (Notification.NotificationType.BOOKING_CREATED, "\u0417\u0430\u044f\u0432\u043a\u0430 \u043d\u0430 \u0437\u0430\u043f\u0438\u0441\u044c \u0441\u043e\u0437\u0434\u0430\u043d\u0430 \u0438 \u043e\u0436\u0438\u0434\u0430\u0435\u0442 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u0438\u044f."),
        }
        for booking in bookings:
            notification_type, message = messages.get(booking.status, messages[Booking.Status.PENDING])
            Notification.objects.get_or_create(
                booking=booking, notification_type=notification_type,
                defaults={"recipient": booking.client, "message": message,
                         "status": Notification.Status.SENT, "attempts": 1,
                         "sent_at": timezone.now(), "is_read": booking.status == Booking.Status.CANCELLED},
            )

    def _gift_certificates(self, clients):
        requested_name = "\u0410\u043d\u043d\u0430"
        issued_name = "\u041c\u0430\u0440\u0438\u044f"
        GiftCertificateOrder.objects.get_or_create(
            buyer=clients[0],
            recipient_email="gift-recipient@zakolyuka.local",
            defaults={
                "amount": Decimal("1500.00"),
                "recipient_name": requested_name,
                "message": "\u041d\u0435\u0431\u043e\u043b\u044c\u0448\u043e\u0439 \u043f\u043e\u0434\u0430\u0440\u043e\u043a \u0434\u043b\u044f \u0442\u0435\u0431\u044f",
            },
        )
        GiftCertificateOrder.objects.get_or_create(
            buyer=clients[1],
            recipient_email="recipient-two@zakolyuka.local",
            defaults={
                "amount": Decimal("2000.00"),
                "recipient_name": issued_name,
                "message": "\u041f\u0440\u0438\u044f\u0442\u043d\u043e\u0433\u043e \u0434\u043d\u044f \u0437\u0430\u0431\u043e\u0442\u044b \u043e \u0441\u0435\u0431\u0435",
                "status": GiftCertificateOrder.Status.ISSUED,
                "code": "ZAK-DEMO2026",
                "issued_at": timezone.now(),
            },
        )

    def _portfolio_works(self, clients):
        fixture_dir = Path(__file__).resolve().parents[3] / "portfolio" / "fixtures"
        works = [
            ("\u041c\u0410\u041a\u0415\u0422 \u2014 \u0423\u0445\u043e\u0434 \u0438 \u0441\u0438\u044f\u043d\u0438\u0435", "\u0414\u0435\u043c\u043e-\u0444\u043e\u0442\u043e. \u041f\u043e\u0437\u0436\u0435 \u043a\u043e\u0441\u043c\u0435\u0442\u043e\u043b\u043e\u0433 \u0437\u0430\u043c\u0435\u043d\u0438\u0442 \u0435\u0433\u043e \u0441\u0432\u043e\u0438\u043c \u0441\u043d\u0438\u043c\u043a\u043e\u043c.", 24),
            ("\u041c\u0410\u041a\u0415\u0422 \u2014 \u0414\u0435\u043b\u0438\u043a\u0430\u0442\u043d\u0430\u044f \u0447\u0438\u0441\u0442\u043a\u0430", "\u041f\u0440\u0438\u043c\u0435\u0440 \u043f\u043e\u0434\u043f\u0438\u0441\u0438 \u043a \u0440\u0430\u0431\u043e\u0442\u0435 \u0438 \u0441\u0447\u0451\u0442\u0447\u0438\u043a\u043e\u0432.", 17),
            ("\u041c\u0410\u041a\u0415\u0422 \u2014 \u0423\u0432\u043b\u0430\u0436\u043d\u0435\u043d\u0438\u0435", "\u0422\u0435\u0441\u0442\u043e\u0432\u0430\u044f \u043f\u0443\u0431\u043b\u0438\u043a\u0430\u0446\u0438\u044f \u0434\u043b\u044f \u0433\u0430\u043b\u0435\u0440\u0435\u0438.", 9),
        ]
        for index, (title, caption, views) in enumerate(works, start=1):
            work, created = PortfolioWork.objects.get_or_create(
                title=title,
                defaults={"caption": caption, "views_count": views},
            )
            if created or not work.image:
                image_path = fixture_dir / f"demo_portfolio_{index}.png"
                work.image.save(image_path.name, ContentFile(image_path.read_bytes()), save=True)
            if created:
                work.liked_by.add(*clients[:index])
        return len(works)
