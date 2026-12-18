from django.shortcuts import render
from .serializers import ServiceSerializer
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from .models import Service
from .permissions import IsCosmetologist
from rest_framework.response import Response
from rest_framework import status


class ServiceViewset(ModelViewSet):
    serializer_class = ServiceSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        return [IsCosmetologist()]

    def destroy(self, request, *args, **kwargs):
        service = self.get_object()
        service.is_active = False
        service.save(update_fields=["is_active", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    def perform_update(self, serializer):
        service = serializer.instance
        previous_image_name = service.image.name
        image_storage = service.image.storage
        updated_service = serializer.save()
        if previous_image_name and previous_image_name != updated_service.image.name:
            image_storage.delete(previous_image_name)

    def get_queryset(self):
        if (
            self.request.user.is_authenticated
            and self.request.user.role == "cosmetologist"
        ):
            return Service.objects.all()

        return Service.objects.filter(is_active=True)
