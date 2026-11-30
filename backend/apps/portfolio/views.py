from django.db.models import F
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from apps.services.permissions import IsCosmetologist
from .models import PortfolioWork
from .serializers import PortfolioWorkSerializer


class PortfolioWorkViewSet(ModelViewSet):
    serializer_class = PortfolioWorkSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return PortfolioWork.objects.prefetch_related("liked_by").all()

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsCosmetologist()]
        return [IsAuthenticated()]

    def perform_destroy(self, instance):
        stored_image = instance.image
        instance.delete()
        if stored_image:
            stored_image.delete(save=False)

    @action(detail=True, methods=["post"])
    def like(self, request, pk=None):
        work = self.get_object()
        relation = work.liked_by
        if relation.filter(pk=request.user.pk).exists():
            relation.remove(request.user)
            is_liked = False
        else:
            relation.add(request.user)
            is_liked = True
        return Response({"is_liked": is_liked, "likes_count": relation.count()})

    @action(detail=True, methods=["post"])
    def view(self, request, pk=None):
        PortfolioWork.objects.filter(pk=self.get_object().pk).update(views_count=F("views_count") + 1)
        work = self.get_object()
        return Response({"views_count": work.views_count})

