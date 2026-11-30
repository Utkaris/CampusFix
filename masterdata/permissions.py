
from rest_framework.permissions import BasePermission, SAFE_METHODS

from accounts.permissions import IsCampusAdmin


class IsCampusAdminOrReadOnly(BasePermission):
    message = "Only campus administrators can modify master data."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(
                request.user
                and request.user.is_authenticated
                and request.user.is_active
            )

        return IsCampusAdmin().has_permission(request, view)
