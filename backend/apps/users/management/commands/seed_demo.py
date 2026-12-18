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
            ("Чистка лица", "Деликатное очищение и уход по типу кожи.", "Активные воспаления, острые инфекции кожи, свежие повреждения.", Decimal("1500.00"), Decimal("2500.00"), "за процедуру", Decimal("250.00"), 60),
            ("Пилинг", "Обновляющая процедура для ровного тона кожи.", "Беременность, активный герпес, повреждённая кожа или приём изотретиноина.", Decimal("1800.00"), Decimal("3500.00"), "за процедуру", Decimal("400.00"), 45),
            ("Уходовая процедура", "Увлажнение и восстановление защитного барьера.", "Индивидуальная непереносимость компонентов, открытые повреждения кожи.", Decimal("1200.00"), Decimal("2800.00"), "за процедуру", Decimal("300.00"), 75),
            ("Массаж лица", "Расслабляющий массаж для тонуса и сияния кожи.", "Острые воспаления и инфекции кожи, недавние инъекции или операции.", Decimal("1000.00"), Decimal("1800.00"), "за процедуру", Decimal("120.00"), 40),
            ("Биоревитализация", "Инъекционное увлажнение и улучшение качества кожи.", "Беременность и лактация, аутоиммунные заболевания, аллергия на компоненты.", Decimal("2500.00"), Decimal("6000.00"), "за 1 мл", Decimal("900.00"), 45),
        ]
        services = []
        for name, description, contraindications, price_min, price_max, price_unit, material_cost, duration in data:
            service, created = Service.objects.get_or_create(name=name, defaults={
                "description": description, "contraindications": contraindications,
                "price_min": price_min, "price_max": price_max, "price_unit": price_unit,
                "material_cost": material_cost, "duration_minutes": duration,
            })
            changed = []
            if not service.contraindications:
                service.contraindications = contraindications
                changed.append("contraindications")
            if service.price_min == service.price_max and price_max > price_min:
                service.price_min = price_min
                service.price_max = price_max
                changed.append("price_min")
                changed.append("price_max")
            if changed:
                changed.append("updated_at")
                service.save(update_fields=changed)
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
                    "total_price": service.price_min,
                    "price_max": service.price_max,
                    "price_unit": service.price_unit,
                    "material_cost": service.material_cost,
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

    LEGACY_PORTFOLIO_TITLES = (
        "МАКЕТ — Уход и сияние",
        "МАКЕТ — Деликатная чистка",
        "МАКЕТ — Увлажнение",
    )

    def _portfolio_works(self, clients):
        fixture_dir = Path(__file__).resolve().parents[3] / "portfolio" / "fixtures"
        for legacy in PortfolioWork.objects.filter(title__in=self.LEGACY_PORTFOLIO_TITLES):
            stored_files = [stored for stored in (legacy.image, legacy.video) if stored]
            legacy.delete()
            for stored in stored_files:
                stored.delete(save=False)

        works = [
            ("Уход и сияние", "Глубокое увлажнение и работа с микрорельефом кожи. Свежесть и ровный тон сразу после процедуры.", 24),
            ("Деликатная чистка", "Очищение пор и работа с воспалениями без агрессии к защитному барьеру кожи.", 17),
            ("Массаж лица", "Лимфодренажный массаж снимает напряжение, улучшает микроциркуляцию и подчёркивает овал лица.", 31),
            ("Расслабляющий массаж", "Мягкая техника с маслами для глубокого расслабления и сияния кожи.", 14),
            ("Домашний уход", "Подбор ухода для поддержания результата между визитами к косметологу.", 22),
            ("Сияние без фильтров", "Естественное сияние кожи и лёгкий образ после уходовой процедуры.", 11),
            ("Ритуал для кожи", "Спокойный уход, расслабление и забота о себе в тишине студии.", 19),
            ("Образ к событию", "Ухоженная кожа и аккуратный макияж для особого случая.", 9),
        ]
        for index, (title, caption, views) in enumerate(works, start=1):
            work, created = PortfolioWork.objects.get_or_create(
                title=title,
                defaults={"caption": caption, "views_count": views},
            )
            if created or not work.image:
                image_path = fixture_dir / f"demo_portfolio_{index}.jpg"
                work.image.save(image_path.name, ContentFile(image_path.read_bytes()), save=True)
            if created:
                like_count = ((index - 1) % len(clients)) + 1
                work.liked_by.add(*clients[:like_count])
        return len(works)
