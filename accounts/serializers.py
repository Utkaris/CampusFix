
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from rest_framework import serializers

from .models import User


# 1. REGISTRATION
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        validators=[validate_password]
    )

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "phone",
            "user_type",
            "employee_student_id",
            "password",
        ]
        read_only_fields = ["id"]

    def validate_employee_student_id(self, value):
        return value.strip().upper()

    def validate(self, attrs):
        user_type = attrs.get("user_type")
        student_id = attrs.get("employee_student_id")

        if user_type == User.UserType.STUDENT and not student_id:
            raise serializers.ValidationError({
                "employee_student_id": "Student ID is required."
            })

        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")

        return User.objects.create_user(
            password=password,
            is_active=True,
            **validated_data
        )


# 2. LOGIN
class LoginSerializer(serializers.Serializer):
    employee_student_id = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        employee_student_id = attrs["employee_student_id"].strip().upper()
        password = attrs["password"]

        user = authenticate(
            request=self.context.get("request"),
            employee_student_id=employee_student_id,
            password=password
        )

        if not user:
            raise serializers.ValidationError(
                "Invalid Student/Employee ID or password."
            )

        if not user.is_active:
            raise serializers.ValidationError(
                "This account is inactive."
            )

        attrs["user"] = user
        return attrs


# 3. USER PROFILE
class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "phone",
            "user_type",
            "employee_student_id",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "user_type",
            "employee_student_id",
            "created_at",
        ]


# 4. CHANGE PASSWORD
class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)

    new_password = serializers.CharField(
        write_only=True,
        min_length=8,
        validators=[validate_password]
    )

    def validate_old_password(self, value):
        user = self.context["request"].user

        if not user.check_password(value):
            raise serializers.ValidationError(
                "Current password is incorrect."
            )

        return value

    def validate(self, attrs):
        user = self.context["request"].user

        if attrs["old_password"] == attrs["new_password"]:
            raise serializers.ValidationError({
                "new_password": "New password must differ from the old password."
            })

        return attrs
