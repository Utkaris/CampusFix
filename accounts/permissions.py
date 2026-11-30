from rest_framework.permissions import BasePermission


class IsCampusAdmin(BasePermission):
    message = "Only campus administrators can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.is_active
            and (
                user.is_superuser
                or user.user_type == "CAMPUS_ADMIN"
            )
        )