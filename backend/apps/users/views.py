import logging

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Client
from .serializers import (
    ClientSerializer,
    EmailVerificationSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegistrationResponseSerializer,
    RegistrationSerializer,
    StudioInfoSerializer,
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

class ThrottledTokenObtainPairView(TokenObtainPairView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"


class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"


class StudioInfoView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(responses=StudioInfoSerializer)
    def get(self, request):
        info = dict(settings.STUDIO_INFO)
        info["telegram_bot_username"] = settings.TELEGRAM_BOT_USERNAME
        return Response(info)
