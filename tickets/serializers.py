
from rest_framework import serializers

from masterdata.models import Category, Location
from .models import Ticket, TicketActivity
from .services import create_ticket


class TicketCreateSerializer(serializers.ModelSerializer):

    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.filter(is_active=True)
    )

    location = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.filter(is_active=True)
    )

    class Meta:
        model = Ticket
        fields = [
            "title",
            "description",
            "category",
            "location",
        ]

    def validate_title(self, value):
        value = value.strip()

        if len(value) < 5:
            raise serializers.ValidationError(
                "Title must contain at least 5 characters."
            )

        return value

    def validate_description(self, value):
        value = value.strip()

        if len(value) < 10:
            raise serializers.ValidationError(
                "Please provide a more detailed description."
            )

        return value

    def validate(self, attrs):
        category = attrs["category"]
        location = attrs["location"]

        if not category.default_department.is_active:
            raise serializers.ValidationError({
                "category": "The department assigned to this category is inactive."
            })

        if not location.is_active:
            raise serializers.ValidationError({
                "location": "This location is inactive."
            })

        return attrs

    def create(self, validated_data):
        request = self.context["request"]

        try:
            return create_ticket(
                reporter=request.user,
                title=validated_data["title"],
                description=validated_data["description"],
                category=validated_data["category"],
                location=validated_data["location"],
            )
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))


class TicketActivitySerializer(serializers.ModelSerializer):

    actor_name = serializers.CharField(
        source="actor.full_name",
        read_only=True
    )

    class Meta:
        model = TicketActivity
        fields = [
            "id",
            "actor_name",
            "action",
            "from_status",
            "to_status",
            "message",
            "visibility",
            "created_at",
        ]

        read_only_fields = fields


class TicketListSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True
    )

    location_name = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            "id",
            "ticket_code",
            "title",
            "category_name",
            "location_name",
            "department_name",
            "priority",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_location_name(self, obj):
        return str(obj.location)


class TicketDetailSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    location_name = serializers.SerializerMethodField()

    department_name = serializers.CharField(
        source="department.name",
        read_only=True
    )

    reporter_name = serializers.CharField(
        source="reporter.full_name",
        read_only=True
    )

    assignee_name = serializers.CharField(
        source="assignee.full_name",
        read_only=True,
        allow_null=True
    )

    activities = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            "id",
            "ticket_code",
            "title",
            "description",
            "category",
            "category_name",
            "location",
            "location_name",
            "reporter",
            "reporter_name",
            "department",
            "department_name",
            "assignee",
            "assignee_name",
            "priority",
            "status",
            "is_common_area",
            "due_at",
            "resolved_at",
            "closed_at",
            "created_at",
            "updated_at",
            "activities",
        ]

        read_only_fields = fields

    def get_location_name(self, obj):
        return str(obj.location)

    def get_activities(self, obj):
        request = self.context.get("request")

        activities = obj.activities.select_related("actor").all()

        if not request or not request.user.is_authenticated:
            activities = activities.filter(
                visibility=TicketActivity.Visibility.PUBLIC
            )

        else:
            user = request.user

            can_view_internal = (
                user.is_superuser
                or user.user_type == "CAMPUS_ADMIN"
                or (
                    user.user_type == "DEPARTMENT_COORDINATOR"
                    and user.coordinated_departments.filter(
                        pk=obj.department_id
                    ).exists()
                )
                or (
                    user.user_type in ["STAFF", "TECHNICIAN"]
                    and obj.assignee_id == user.id
                )
            )

            if not can_view_internal:
                activities = activities.filter(
                    visibility=TicketActivity.Visibility.PUBLIC
                )

        return TicketActivitySerializer(
            activities,
            many=True,
            context=self.context
        ).data
