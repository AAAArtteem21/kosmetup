from rest_framework.permissions import BasePermission
from apps.users.models import Client

class IsCosmetologist(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == Client.Role.COSMETOLOGIST
        )

class IsClient(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == Client.Role.CLIENT
        )
