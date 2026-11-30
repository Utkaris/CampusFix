
from rest_framework import serializers

from accounts.models import User
from .models import Department, Location, Category


class DepartmentSerializer(serializers.ModelSerializer):
    coordinators = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(
            is_active=True,
            user_type=User.UserType.DEPARTMENT_COORDINATOR
        ),
        many=True,
        required=False
    )

    class Meta:
        model = Department
        fields = [
            "id",
            "name",
            "code",
            "coordinators",
            "service_hours",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_code(self, value):
        return value.strip().upper()

    def validate_name(self, value):
        return value.strip()


class LocationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Location
        fields = [
            "id",
            "campus",
            "building",
            "block",
            "floor",
            "room",
            "location_code",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_location_code(self, value):
        return value.strip().upper()

    def validate(self, attrs):
        for field in ["campus", "building", "block", "floor", "room"]:
            if field in attrs and isinstance(attrs[field], str):
                attrs[field] = attrs[field].strip()

        return attrs


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "parent",
            "default_department",
            "default_priority",
            "evidence_required",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_name(self, value):
        return value.strip()

    def validate(self, attrs):
        parent = attrs.get(
            "parent",
            getattr(self.instance, "parent", None)
        )

        department = attrs.get(
            "default_department",
            getattr(self.instance, "default_department", None)
        )

        if parent:
            if self.instance and parent.pk == self.instance.pk:
                raise serializers.ValidationError({
                    "parent": "A category cannot be its own parent."
                })

            if parent.parent_id:
                raise serializers.ValidationError({
                    "parent": "Subcategories cannot have their own subcategories."
                })

            if department and parent.default_department_id != department.pk:
                raise serializers.ValidationError({
                    "default_department": (
                        "A subcategory must use the same department "
                        "as its parent category."
                    )
                })

        return attrs
