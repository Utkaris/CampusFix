from django.shortcuts import get_object_or_404

from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import User
from .permissions import IsCampusAdmin
from .admin_serializers import (
    AdminUserSerializer,
    UpdateUserRoleSerializer,
    UpdateUserStatusSerializer,
)


class UserListView(generics.ListAPIView):
    queryset = User.objects.all().order_by("-created_at")
    serializer_class = AdminUserSerializer
    permission_classes = [IsCampusAdmin]


class UserDetailView(generics.RetrieveAPIView):
    queryset = User.objects.all()
    serializer_class = AdminUserSerializer
    permission_classes = [IsCampusAdmin]
    lookup_field = "id"


class UserUpdateView(generics.UpdateAPIView):
    queryset = User.objects.all()
    serializer_class = AdminUserSerializer
    permission_classes = [IsCampusAdmin]
    lookup_field = "id"
    http_method_names = ["patch", "head", "options"]


class UpdateUserRoleView(APIView):
    permission_classes = [IsCampusAdmin]

    def patch(self, request, id):
        user = get_object_or_404(User, id=id)

        serializer = UpdateUserRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_role = serializer.validated_data["user_type"]

        # Only Django superusers can assign the CAMPUS_ADMIN role.
        if (
            new_role == User.UserType.CAMPUS_ADMIN
            and not request.user.is_superuser
        ):
            return Response(
                {"detail": "Only a superuser can assign the campus administrator role."},
                status=403,
            )

        user.user_type = new_role
        user.save(update_fields=["user_type"])

        return Response({
            "message": "User role updated successfully.",
            "user": AdminUserSerializer(user).data,
        })


class UpdateUserStatusView(APIView):
    permission_classes = [IsCampusAdmin]

    def patch(self, request, id):
        user = get_object_or_404(User, id=id)

        # Prevent an administrator from accidentally disabling their own account.
        if user.id == request.user.id:
            return Response(
                {"detail": "You cannot deactivate your own account."},
                status=400,
            )

        serializer = UpdateUserStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user.is_active = serializer.validated_data["is_active"]
        user.save(update_fields=["is_active"])

        return Response({
            "message": "User status updated successfully.",
            "user": AdminUserSerializer(user).data,
        })