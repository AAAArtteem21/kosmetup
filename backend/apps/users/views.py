import logging

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
import uuid
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Client, StudioProfile
from .serializers import (
    ClientSerializer,
    EmailVerificationSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegistrationResponseSerializer,
    RegistrationSerializer,
    STUDIO_EDITABLE_FIELDS,
    StudioInfoSerializer,
    StudioInfoUpdateSerializer,
)

logger = logging.getLogger(__name__)


def make_email_verification_token(user):
    return signing.dumps(
        {"uid": str(user.pk), "email": user.email.strip().lower()},
        salt="zakolyuka-email-verify",
    )


def send_verification_email(user):
    token = make_email_verification_token(user)
    link = f"{settings.FRONTEND_URL}/?verify_email={token}"
    try:
        send_mail(
            subject="Zakolyuka — подтвердите электронную почту",
            message=(
                f"Здравствуйте, {user.first_name or user.username}!\n\n"
                "Подтвердите адрес электронной почты, перейдя по ссылке:\n"
                f"{link}\n\n"
                "Если вы не регистрировались в Zakolyuka, просто проигнорируйте письмо."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception as exc:  # pragma: no cover - delivery depends on SMTP
        logger.warning("Could not send verification email to %s: %s", user.email, exc)


def send_password_reset_email(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
    try:
        send_mail(
            subject="Zakolyuka — восстановление пароля",
            message=(
                f"Здравствуйте, {user.first_name or user.username}!\n\n"
                "Чтобы задать новый пароль, перейдите по ссылке:\n"
                f"{link}\n\n"
                f"Ссылка действует {max(1, settings.PASSWORD_RESET_TIMEOUT // 60)} минут. "
                "Если вы не запрашивали восстановление, проигнорируйте письмо."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception as exc:  # pragma: no cover - delivery depends on SMTP
        logger.warning("Could not send password reset email to %s: %s", user.email, exc)


class RegisterView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"

    @extend_schema(
        request=RegistrationSerializer,
        responses={status.HTTP_201_CREATED: RegistrationResponseSerializer},
    )
    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_verification_email(user)
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": ClientSerializer(user).data,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )


class MeView(generics.RetrieveUpdateAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = ClientSerializer

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return ProfileUpdateSerializer
        return ClientSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        previous_email = request.user.email
        serializer = self.get_serializer(
            request.user,
            data=request.data,
            partial=kwargs.pop("partial", False),
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        if request.user.email.lower() != (previous_email or "").lower():
            send_verification_email(request.user)
        return Response(ClientSerializer(request.user).data)


class LogoutView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(request={"application/json": {"type": "object", "properties": {"refresh": {"type": "string"}}}})
    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh or not isinstance(refresh, str):
            raise ValidationError({"refresh": "Укажите refresh-токен."})
        try:
            token = RefreshToken(refresh)
            token_user_id = token.payload.get("user_id")
            if token_user_id is None or str(token_user_id) != str(request.user.pk):
                raise ValidationError({"refresh": "Токен принадлежит другому пользователю."})
            token.blacklist()
        except TokenError as exc:
            raise ValidationError({"refresh": "Токен недействителен."}) from exc
        return Response(status=status.HTTP_205_RESET_CONTENT)


class PasswordChangeView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(request=PasswordChangeSerializer, responses={200: {"type": "object"}})
    def post(self, request):
        serializer = PasswordChangeSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Пароль изменён."})


class PasswordResetRequestView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"

    @extend_schema(request=PasswordResetRequestSerializer, responses={200: {"type": "object"}})
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = Client.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            send_password_reset_email(user)
        return Response({
            "detail": "Если аккаунт с таким email существует, письмо с инструкциями отправлено."
        })


class PasswordResetConfirmView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"

    @extend_schema(request=PasswordResetConfirmSerializer, responses={200: {"type": "object"}})
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user_id = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
            user = Client.objects.get(pk=user_id)
        except (Client.DoesNotExist, ValueError, TypeError, UnicodeDecodeError, ValidationError):
            user = None
        token = serializer.validated_data["token"]
        if not user or not default_token_generator.check_token(user, token):
            raise ValidationError("Ссылка восстановления недействительна или истекла.")
        new_password = serializer.validated_data["new_password"]
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError({"new_password": exc.messages})
        user.set_password(new_password)
        user.save(update_fields=["password"])
        return Response({"detail": "Пароль обновлён. Войдите с новым паролем."})


class VerifyEmailView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"

    @extend_schema(request=EmailVerificationSerializer, responses={200: {"type": "object"}})
    def post(self, request):
        serializer = EmailVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = serializer.validated_data["token"]
        try:
            payload = signing.loads(
                token,
                salt="zakolyuka-email-verify",
                max_age=settings.EMAIL_VERIFICATION_MAX_AGE,
            )
        except signing.BadSignature as exc:
            raise ValidationError("Ссылка подтверждения недействительна или истекла.") from exc
        user = Client.objects.filter(pk=payload.get("uid")).first()
        if not user:
            raise ValidationError("Пользователь не найден.")
        if payload.get("email") != user.email.strip().lower():
            raise ValidationError("Ссылка подтверждения устарела. Запросите новое письмо.")
        if user.email_verified_at is None:
            user.email_verified_at = timezone.now()
            user.save(update_fields=["email_verified_at"])
        return Response({"detail": "Электронная почта подтверждена."})


class ResendVerificationView(APIView):
    permission_classes = (IsAuthenticated,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"

    def post(self, request):
        if request.user.email_verified_at is None:
            send_verification_email(request.user)
            return Response({"detail": "Письмо для подтверждения отправлено."})
        return Response({"detail": "Электронная почта уже подтверждена."})

class AccountDataExportView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(responses={200: {"type": "object"}})
    def get(self, request):
        from apps.bookings.models import Booking, WaitlistEntry
        from apps.bookings.serializers import BookingSerializer, WaitlistEntrySerializer
        from apps.gift_certificates.models import GiftCertificateOrder
        from apps.notifications.models import Notification

        user = request.user
        bookings = Booking.objects.filter(client=user).select_related("service")
        notifications = Notification.objects.filter(recipient=user)
        certificate_orders = GiftCertificateOrder.objects.filter(buyer=user)
        waitlist_entries = WaitlistEntry.objects.filter(client=user).select_related("service")

        return Response({
            "exported_at": timezone.now().isoformat(),
            "profile": ClientSerializer(user).data,
            "bookings": BookingSerializer(
                bookings,
                many=True,
                context={"request": request},
            ).data,
            "notifications": [
                {
                    "id": str(notification.id),
                    "notification_type": notification.notification_type,
                    "status": notification.status,
                    "message": notification.message,
                    "is_read": notification.is_read,
                    "created_at": notification.created_at.isoformat(),
                    "sent_at": notification.sent_at.isoformat() if notification.sent_at else None,
                }
                for notification in notifications
            ],
            "gift_certificate_orders": [
                {
                    "id": str(order.id),
                    "amount": str(order.amount),
                    "status": order.status,
                    "recipient_name": order.recipient_name,
                    "recipient_email": order.recipient_email,
                    "message": order.message,
                    "code": order.code,
                    "expires_at": order.expires_at.isoformat() if order.expires_at else None,
                    "redeemed_at": order.redeemed_at.isoformat() if order.redeemed_at else None,
                    "created_at": order.created_at.isoformat(),
                    "issued_at": order.issued_at.isoformat() if order.issued_at else None,
                }
                for order in certificate_orders
            ],
            "waitlist_entries": WaitlistEntrySerializer(waitlist_entries, many=True).data,
        })


class AccountDeleteView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        request={"application/json": {"type": "object", "properties": {"password": {"type": "string"}}}},
        responses={204: None},
    )
    def delete(self, request):
        password = request.data.get("password")
        if not isinstance(password, str) or not password:
            raise ValidationError({"password": "Введите пароль для удаления аккаунта."})
        if not request.user.check_password(password):
            raise ValidationError({"password": "Неверный пароль."})
        if request.user.role == Client.Role.COSMETOLOGIST:
            raise ValidationError({
                "detail": "Аккаунт косметолога нельзя удалить через API."
            })

        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        from apps.bookings.models import Booking, WaitlistEntry
        from apps.notifications.models import Notification

        with transaction.atomic():
            user = Client.objects.select_for_update().get(pk=request.user.pk)
            Booking.objects.filter(
                client=user,
                status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
            ).update(status=Booking.Status.CANCELLED, updated_at=timezone.now())
            WaitlistEntry.objects.filter(client=user).delete()
            Notification.objects.filter(recipient=user).delete()
            user.liked_portfolio_works.clear()
            for outstanding_token in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(token=outstanding_token)
            suffix = uuid.uuid4().hex
            user.username = f"deleted-{suffix[:16]}"
            user.email = f"deleted-{suffix}@deleted.invalid"
            user.first_name = ""
            user.last_name = ""
            user.care_notes = ""
            user.telegram_chat_id = ""
            user.is_active = False
            user.set_unusable_password()
            user.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ThrottledTokenObtainPairView(TokenObtainPairView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"


class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"


class CanEditStudio(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Client.Role.COSMETOLOGIST
        )


def build_studio_info():
    defaults = dict(settings.STUDIO_INFO)
    profile = StudioProfile.objects.filter(pk=StudioProfile.SINGLETON_PK).first()
    if profile is None:
        info = {field: defaults.get(field, "") for field in STUDIO_EDITABLE_FIELDS}
    else:
        info = {field: getattr(profile, field) or "" for field in STUDIO_EDITABLE_FIELDS}
    info["telegram_bot_username"] = settings.TELEGRAM_BOT_USERNAME
    return info


class StudioInfoView(APIView):
    def get_permissions(self):
        if self.request.method == "PATCH":
            return [CanEditStudio()]
        return [AllowAny()]

    @extend_schema(responses=StudioInfoSerializer)
    def get(self, request):
        return Response(build_studio_info())

    @extend_schema(request=StudioInfoUpdateSerializer, responses=StudioInfoSerializer)
    def patch(self, request):
        profile = StudioProfile.objects.filter(pk=StudioProfile.SINGLETON_PK).first()
        if profile is None:
            defaults = dict(settings.STUDIO_INFO)
            profile = StudioProfile(
                pk=StudioProfile.SINGLETON_PK,
                **{field: defaults.get(field, "") for field in STUDIO_EDITABLE_FIELDS},
            )
        serializer = StudioInfoUpdateSerializer(
            profile, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(build_studio_info())
