
from django.db import transaction, IntegrityError
from django.utils import timezone
from django.core.exceptions import PermissionDenied, ValidationError
from .models import Ticket, TicketActivity, TicketSequence

from accounts.models import User

def get_next_ticket_code():
    """
    Generate a sequential ticket code for the current year.

    The sequence row is locked during incrementing so concurrent
    ticket requests cannot receive the same number.
    """
    year = timezone.localdate().year

    try:
        with transaction.atomic():
            sequence, created = TicketSequence.objects.get_or_create(
                year=year,
                defaults={"last_number": 0},
            )

            sequence = TicketSequence.objects.select_for_update().get(
                pk=sequence.pk
            )

            sequence.last_number += 1
            sequence.save(update_fields=["last_number"])

            return f"CF-{year}-{sequence.last_number:06d}"

    except IntegrityError:
        # Another request may have created this year's sequence first.
        # Retry after that transaction has completed.
        with transaction.atomic():
            sequence = TicketSequence.objects.select_for_update().get(
                year=year
            )

            sequence.last_number += 1
            sequence.save(update_fields=["last_number"])

            return f"CF-{year}-{sequence.last_number:06d}"


@transaction.atomic
def create_ticket(
    *,
    reporter,
    title,
    description,
    category,
    location,
    is_common_area=False,
):
    """
    Create a ticket and its initial activity atomically.
    """

    if not category.is_active:
        raise ValueError("This category is inactive.")

    if not location.is_active:
        raise ValueError("This location is inactive.")

    department = category.default_department

    if not department.is_active:
        raise ValueError("The category's department is inactive.")

    ticket_code = get_next_ticket_code()

    ticket = Ticket.objects.create(
        ticket_code=ticket_code,
        title=title,
        description=description,
        category=category,
        location=location,
        reporter=reporter,
        department=department,
        priority=category.default_priority,
        status=Ticket.Status.SUBMITTED,
        is_common_area=is_common_area,
    )

    TicketActivity.objects.create(
        ticket=ticket,
        actor=reporter,
        action="TICKET_CREATED",
        from_status=None,
        to_status=Ticket.Status.SUBMITTED,
        message="Complaint submitted successfully.",
        visibility=TicketActivity.Visibility.PUBLIC,
    )

    return ticket


def is_campus_admin(user):
    return (
        user.is_authenticated
        and user.is_active
        and (
            user.is_superuser
            or user.user_type == User.UserType.CAMPUS_ADMIN
        )
    )


def can_manage_department(user, department):
    if is_campus_admin(user):
        return True

    return (
        user.is_authenticated
        and user.is_active
        and user.user_type == User.UserType.DEPARTMENT_COORDINATOR
        and user.coordinated_departments.filter(
            pk=department.pk,
            is_active=True,
        ).exists()
    )


@transaction.atomic
def assign_ticket(*, ticket_id, actor, assignee, message=""):
    """
    Assign or reassign a ticket to an active staff member or technician.
    Only an authorized department coordinator or campus admin can assign.
    """

    ticket = Ticket.objects.select_for_update().get(pk=ticket_id)

    if not can_manage_department(actor, ticket.department):
        raise PermissionDenied(
            "You cannot assign tickets outside your authorized department."
        )

    if not assignee.is_active:
        raise ValidationError("The selected user is inactive.")

    if assignee.user_type not in [
        User.UserType.STAFF,
        User.UserType.TECHNICIAN,
    ]:
        raise ValidationError(
            "Tickets can only be assigned to staff or technicians."
        )

    if ticket.status not in [
        Ticket.Status.SUBMITTED,
        Ticket.Status.UNDER_REVIEW,
        Ticket.Status.ASSIGNED,
        Ticket.Status.REOPENED,
    ]:
        raise ValidationError(
            "This ticket cannot be assigned in its current status."
        )

    previous_assignee = ticket.assignee
    previous_status = ticket.status

    ticket.assignee = assignee
    ticket.status = Ticket.Status.ASSIGNED
    ticket.save(update_fields=["assignee", "status", "updated_at"])

    action = (
        "TICKET_REASSIGNED"
        if previous_assignee
        else "TICKET_ASSIGNED"
    )

    TicketActivity.objects.create(
        ticket=ticket,
        actor=actor,
        action=action,
        from_status=previous_status,
        to_status=Ticket.Status.ASSIGNED,
        message=message or f"Ticket assigned to {assignee.full_name}.",
        visibility=TicketActivity.Visibility.PUBLIC,
    )

    return ticket


@transaction.atomic
def change_ticket_status(*, ticket_id, actor, new_status, message=""):
    """
    Apply an authorized ticket status transition and record its activity.
    """

    ticket = Ticket.objects.select_for_update().get(pk=ticket_id)

    if not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied("An active account is required.")

    current_status = ticket.status
    is_admin = is_campus_admin(actor)
    is_coordinator = can_manage_department(actor, ticket.department)
    is_reporter = ticket.reporter_id == actor.pk
    is_assignee = ticket.assignee_id == actor.pk

    # Coordinator / administrator workflow
    if new_status == Ticket.Status.UNDER_REVIEW:
        if not is_coordinator:
            raise PermissionDenied(
                "Only the department coordinator or campus administrator "
                "can review tickets."
            )

        if current_status not in [
            Ticket.Status.SUBMITTED,
            Ticket.Status.REOPENED,
        ]:
            raise ValidationError("Invalid transition to Under Review.")

    elif new_status == Ticket.Status.ASSIGNED:
        raise ValidationError(
            "Use the assignment endpoint to assign a ticket."
        )

    # Assigned staff workflow
    elif new_status == Ticket.Status.IN_PROGRESS:
        if not is_assignee:
            raise PermissionDenied(
                "Only the assigned staff member can start the work."
            )

        if current_status != Ticket.Status.ASSIGNED:
            raise ValidationError("Only assigned tickets can be started.")

    elif new_status == Ticket.Status.ON_HOLD:
        if not (is_assignee or is_coordinator):
            raise PermissionDenied(
                "Only assigned staff or the department coordinator "
                "can put this ticket on hold."
            )

        if current_status != Ticket.Status.IN_PROGRESS:
            raise ValidationError(
                "Only an in-progress ticket can be put on hold."
            )

        if not message.strip():
            raise ValidationError(
                "A reason and next action are required when putting "
                "a ticket on hold."
            )

    elif new_status == Ticket.Status.RESOLVED:
        if not is_assignee:
            raise PermissionDenied(
                "Only the assigned staff member can resolve this ticket."
            )

        if current_status not in [
            Ticket.Status.IN_PROGRESS,
            Ticket.Status.ON_HOLD,
        ]:
            raise ValidationError(
                "Only an in-progress or on-hold ticket can be resolved."
            )

        if not message.strip():
            raise ValidationError(
                "Please provide completion details."
            )

        ticket.resolved_at = timezone.now()

    elif new_status == Ticket.Status.CLOSED:
        if not (is_reporter or is_admin):
            raise PermissionDenied(
                "Only the reporter or campus administrator can close "
                "a resolved ticket."
            )

        if current_status != Ticket.Status.RESOLVED:
            raise ValidationError(
                "Only resolved tickets can be closed."
            )

        ticket.closed_at = timezone.now()

    elif new_status == Ticket.Status.REOPENED:
        if not is_reporter:
            raise PermissionDenied(
                "Only the reporter can request reopening."
            )

        if current_status not in [
            Ticket.Status.RESOLVED,
            Ticket.Status.CLOSED,
        ]:
            raise ValidationError(
                "Only resolved or closed tickets can be reopened."
            )

        if not message.strip():
            raise ValidationError(
                "Please provide a reason for reopening."
            )

        ticket.resolved_at = None
        ticket.closed_at = None

    else:
        raise ValidationError("Unsupported ticket status.")

    ticket.status = new_status

    update_fields = ["status", "updated_at"]

    if new_status == Ticket.Status.RESOLVED:
        update_fields.append("resolved_at")

    if new_status == Ticket.Status.CLOSED:
        update_fields.append("closed_at")

    if new_status == Ticket.Status.REOPENED:
        update_fields.extend(["resolved_at", "closed_at"])

    ticket.save(update_fields=update_fields)

    visibility = (
        TicketActivity.Visibility.INTERNAL
        if new_status == Ticket.Status.UNDER_REVIEW
        else TicketActivity.Visibility.PUBLIC
    )

    TicketActivity.objects.create(
        ticket=ticket,
        actor=actor,
        action=f"STATUS_CHANGED_TO_{new_status}",
        from_status=current_status,
        to_status=new_status,
        message=message.strip(),
        visibility=visibility,
    )

    return ticket
