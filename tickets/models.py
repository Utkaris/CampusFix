
import uuid

from django.db import models
from django.conf import settings


class Ticket(models.Model):

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        ASSIGNED = "ASSIGNED", "Assigned"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        ON_HOLD = "ON_HOLD", "On Hold"
        RESOLVED = "RESOLVED", "Resolved"
        CLOSED = "CLOSED", "Closed"
        REOPENED = "REOPENED", "Reopened"

    class Priority(models.TextChoices):
        CRITICAL = "CRITICAL", "Critical"
        HIGH = "HIGH", "High"
        MEDIUM = "MEDIUM", "Medium"
        LOW = "LOW", "Low"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    ticket_code = models.CharField(
        max_length=30,
        unique=True,
        editable=False
    )

    title = models.CharField(max_length=200)
    description = models.TextField()

    category = models.ForeignKey(
        "masterdata.Category",
        on_delete=models.PROTECT,
        related_name="tickets"
    )

    location = models.ForeignKey(
        "masterdata.Location",
        on_delete=models.PROTECT,
        related_name="tickets"
    )

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reported_tickets"
    )

    department = models.ForeignKey(
        "masterdata.Department",
        on_delete=models.PROTECT,
        related_name="tickets"
    )

    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="assigned_tickets"
    )

    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED
    )

    is_common_area = models.BooleanField(default=False)

    due_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["reporter", "-created_at"],
                name="ticket_reporter_created_idx"
            ),
            models.Index(
                fields=["status", "priority", "due_at"],
                name="ticket_status_priority_due_idx"
            ),
            models.Index(
                fields=["department", "status"],
                name="ticket_department_status_idx"
            ),
            models.Index(
                fields=["location", "category"],
                name="ticket_location_category_idx"
            ),
        ]

    def __str__(self):
        return self.ticket_code


class TicketActivity(models.Model):

    class Visibility(models.TextChoices):
        PUBLIC = "PUBLIC", "Reporter Visible"
        INTERNAL = "INTERNAL", "Internal Staff Only"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name="activities"
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ticket_activities"
    )

    action = models.CharField(max_length=100)

    from_status = models.CharField(
        max_length=20,
        choices=Ticket.Status.choices,
        null=True,
        blank=True
    )

    to_status = models.CharField(
        max_length=20,
        choices=Ticket.Status.choices,
        null=True,
        blank=True
    )

    message = models.TextField(blank=True)

    visibility = models.CharField(
        max_length=10,
        choices=Visibility.choices,
        default=Visibility.PUBLIC
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.ticket.ticket_code} - {self.action}"


class TicketSequence(models.Model):
    year = models.PositiveIntegerField(unique=True)
    last_number = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.year}: {self.last_number}"

class TicketAttachment(models.Model):
    class Visibility(models.TextChoices):
        PUBLIC = "PUBLIC", "Reporter Visible"
        INTERNAL = "INTERNAL", "Internal Staff Only"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name="attachments",
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ticket_attachments",
    )

    storage_key = models.CharField(max_length=500, unique=True)
    file_type = models.CharField(max_length=100)
    file_size = models.PositiveIntegerField()

    visibility = models.CharField(
        max_length=10,
        choices=Visibility.choices,
        default=Visibility.PUBLIC,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ticket.ticket_code} - {self.file_type}"
