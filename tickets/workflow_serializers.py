
from rest_framework import serializers

from accounts.models import User
from .models import Ticket
from .services import assign_ticket, change_ticket_status


class TicketAssignmentSerializer(serializers.Serializer):

    assignee = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(
            is_active=True,
            user_type__in=[
                User.UserType.STAFF,
                User.UserType.TECHNICIAN,
            ],
        )
    )

    message = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=1000,
    )

    def create(self, validated_data):
        request = self.context["request"]

        return assign_ticket(
            ticket_id=self.context["ticket_id"],
            actor=request.user,
            assignee=validated_data["assignee"],
            message=validated_data.get("message", ""),
        )


class TicketStatusSerializer(serializers.Serializer):

    status = serializers.ChoiceField(
        choices=Ticket.Status.choices
    )

    message = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )

    def validate(self, attrs):
        status = attrs["status"]
        message = attrs.get("message", "").strip()

        required_message_statuses = [
            Ticket.Status.ON_HOLD,
            Ticket.Status.RESOLVED,
            Ticket.Status.REOPENED,
        ]

        if status in required_message_statuses and not message:
            raise serializers.ValidationError({
                "message": "A message is required for this status."
            })

        return attrs

    def create(self, validated_data):
        request = self.context["request"]

        return change_ticket_status(
            ticket_id=self.context["ticket_id"],
            actor=request.user,
            new_status=validated_data["status"],
            message=validated_data.get("message", ""),
        )
