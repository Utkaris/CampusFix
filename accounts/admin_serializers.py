from rest_framework import serializers
from .models import User


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "phone",
            "employee_student_id",
            "user_type",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "employee_student_id",
            "user_type",
            "is_active",
            "created_at",
        ]


class UpdateUserRoleSerializer(serializers.Serializer):
    user_type = serializers.ChoiceField(
        choices=User.UserType.choices
    )


class UpdateUserStatusSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()