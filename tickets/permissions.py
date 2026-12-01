
from rest_framework.permissions import BasePermission

from accounts.models import User


class CanCreateTicket(BasePermission):
    message = "Only students and faculty can submit complaints."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.is_active
            and user.user_type in [
                User.UserType.STUDENT,
                User.UserType.FACULTY,
            ]
        )


class CanAccessTicket(BasePermission):
    message = "You do not have permission to access this ticket."

    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated or not user.is_active:
            return False

        if user.is_superuser or user.user_type == User.UserType.CAMPUS_ADMIN:
            return True

        if user.user_type in [
            User.UserType.STUDENT,
            User.UserType.FACULTY,
        ]:
            return obj.reporter_id == user.id

        if user.user_type in [
            User.UserType.STAFF,
            User.UserType.TECHNICIAN,
        ]:
            return obj.assignee_id == user.id

        if user.user_type == User.UserType.DEPARTMENT_COORDINATOR:
            return user.coordinated_departments.filter(
                pk=obj.department_id,
                is_active=True,
            ).exists()

        return False

class CanViewTicketQueue(BasePermission):
    message = "You do not have permission to access the ticket queue."

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated or not user.is_active:
            return False

        return (
            user.is_superuser
            or user.user_type in [
                User.UserType.CAMPUS_ADMIN,
                User.UserType.DEPARTMENT_COORDINATOR,
                User.UserType.STAFF,
                User.UserType.TECHNICIAN,
            ]
        )
