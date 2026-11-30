from rest_framework import serializers
from .models import Booking
from datetime import timedelta, datetime
from django.db import transaction
from apps.users.models import Client
from django.utils import timezone
from apps.schedule.models import Schedule, ScheduleException


class BookingSerializer(serializers.ModelSerializer):
    client_name = serializers.SerializerMethodField()
    client_email = serializers.EmailField(source="client.email", read_only=True)
    client_care_notes = serializers.CharField(source="client.care_notes", read_only=True)
    contact_method = serializers.ChoiceField(
        choices=Booking.ContactMethod.choices,
        required=True,
    )
    contact_value = serializers.CharField(max_length=100, required=True, trim_whitespace=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "client",
            "client_name",
            "client_email",
            "client_care_notes",
            "service",
            "date",
            "start_time",
            "end_time",
            "status",
            "completed_on",
            "total_price",
            "contact_method",
            "contact_value",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "client",
            "client_name",
            "status",
            "completed_on",
            "total_price",
            "end_time",
            "created_at",
            "updated_at",
        ]

    def get_client_name(self, booking):
        return booking.client.get_full_name() or booking.client.username

    def create(self, validated_data):
        with transaction.atomic():
            cosmetologist = Client.objects.select_for_update().get(
                role=Client.Role.COSMETOLOGIST,
            )
            service = validated_data["service"]
            duration_minutes = service.duration_minutes
            start_time = validated_data["start_time"]
            date = validated_data["date"]
            start_datetime = datetime.combine(date, start_time)
            end_datetime = start_datetime + timedelta(minutes=duration_minutes)
            if end_datetime.date() != date:
                raise serializers.ValidationError({
                    "start_time": "Booking cannot cross midnight."
                })
            end_time = end_datetime.time()
            self.validate_working_hours(date, start_time, end_time)
            self.validate_booking_conflicts(date, start_time, end_time)
            validated_data.update({
                "total_price": service.cost,
                "end_time": end_time,
            })
            booking = Booking.objects.create(**validated_data)

            return booking

    def update(self, instance, validated_data):
        with transaction.atomic():
            booking = Booking.objects.select_for_update().get(pk=instance.pk)

            if booking.status in [
                Booking.Status.CANCELLED,
                Booking.Status.COMPLETED,
            ]:
                raise serializers.ValidationError(
                    "Cannot update a cancelled or completed booking."
                )
            booking_datetime = timezone.make_aware(
                datetime.combine(booking.date, booking.start_time)
            )

            if booking_datetime <= timezone.now():
                raise serializers.ValidationError(
                    "Cannot update a booking that has already started."
                )

            service = validated_data.get("service", booking.service)
            start_time = validated_data.get("start_time", booking.start_time)
            date = validated_data.get("date", booking.date)

            start_datetime = datetime.combine(date, start_time)
            end_datetime = start_datetime + timedelta(
                minutes=service.duration_minutes
            )

            if end_datetime.date() != date:
                raise serializers.ValidationError(
                    "Booking cannot cross midnight."
                )

            end_time = end_datetime.time()

            self.validate_working_hours(date, start_time, end_time)

            self.validate_booking_conflicts(
                date,
                start_time,
                end_time,
                booking_id=booking.id,
            )

            validated_data.update({
                "total_price": service.cost,
                "end_time": end_time,
            })

            for field, value in validated_data.items():
                setattr(booking, field, value)
            booking.save()
            return booking


    def validate_service(self, service):
        if not service.is_active:
            raise serializers.ValidationError(
                "This service is inactive."
            )
        return service

    def validate(self, attrs):
        date = attrs.get("date", self.instance.date if self.instance else None)
        start_time = attrs.get(
            "start_time", self.instance.start_time if self.instance else None
        )

        if date is None or start_time is None:
            return attrs

        if date < timezone.localdate():
            raise serializers.ValidationError({
                "date": "Cannot book a date in the past."
            })

        if date == timezone.localdate():
            if start_time <= timezone.localtime().time():
                raise serializers.ValidationError({
                    "start_time": "Cannot book a time in the past."
                })

        return attrs

    def validate_working_hours(self, date, start_time, end_time):
        exception = ScheduleException.objects.filter(date=date).first()

        if exception:
            if exception.is_day_off:
                raise serializers.ValidationError(
                    "Cosmetologist does not work on this date."
                )

            working_intervals = [(exception.start_time, exception.end_time)]
        else:
            working_intervals = list(
                Schedule.objects.filter(
                    weekday=date.weekday(),
                    is_active=True,
                ).values_list("start_time", "end_time")
            )

        if not any(
            working_start <= start_time and end_time <= working_end
            for working_start, working_end in working_intervals
        ):
            raise serializers.ValidationError(
                "Booking time is outside working hours."
            )

    def validate_booking_conflicts(
        self, date, start_time, end_time, booking_id=None
    ):
        conflicting_bookings = Booking.objects.filter(
            date=date,
            start_time__lt=end_time,
            end_time__gt=start_time,
        ).exclude(status=Booking.Status.CANCELLED)

        if booking_id is not None:
            conflicting_bookings = conflicting_bookings.exclude(id=booking_id)

        if conflicting_bookings.exists():
            raise serializers.ValidationError(
                "Conflict with another booking"
            )
