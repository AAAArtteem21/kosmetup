from django.db.models import F
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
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
        if self.action in {"like", "view"}:
            return [IsAuthenticated()]
        return [AllowAny()]

    def perform_destroy(self, instance):
        stored_files = [stored for stored in (instance.image, instance.video) if stored]
        instance.delete()
        for stored in stored_files:
            stored.delete(save=False)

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
        work = self.get_object()
        PortfolioWork.objects.filter(pk=work.pk).update(views_count=F("views_count") + 1)
        work.refresh_from_db(fields=["views_count"])
        return Response({"views_count": work.views_count})

