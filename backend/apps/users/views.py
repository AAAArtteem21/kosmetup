from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    ClientSerializer,
    ProfileUpdateSerializer,
    RegistrationResponseSerializer,
    RegistrationSerializer,
)


class RegisterView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        request=RegistrationSerializer,
        responses={status.HTTP_201_CREATED: RegistrationResponseSerializer},
    )
    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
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
