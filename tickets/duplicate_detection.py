
from django.db.models import Q

from .models import Ticket


ACTIVE_STATUSES = [
    Ticket.Status.SUBMITTED,
    Ticket.Status.UNDER_REVIEW,
    Ticket.Status.ASSIGNED,
    Ticket.Status.IN_PROGRESS,
    Ticket.Status.ON_HOLD,
    Ticket.Status.REOPENED,
]


def normalize_text(value):
    """Normalize text into a set of meaningful words."""
    return {
        word.strip(".,!?;:()[]{}\"'").lower()
        for word in value.split()
        if len(word.strip(".,!?;:()[]{}\"'")) > 2
    }


def check_duplicate_tickets(*, title, category, location):
    """
    Find possible duplicates using the same category, location,
    and title-word similarity.

    This is a lightweight heuristic, not an AI similarity model.
    """
    candidates = Ticket.objects.filter(
        category=category,
        location=location,
        status__in=ACTIVE_STATUSES,
    )

    submitted_words = normalize_text(title)

    matches = 0

    for ticket in candidates.only("title").iterator():
        existing_words = normalize_text(ticket.title)

        if not submitted_words or not existing_words:
            continue

        overlap = len(submitted_words & existing_words)
        similarity = overlap / len(submitted_words | existing_words)

        if similarity >= 0.35:
            matches += 1

    return {
        "has_possible_duplicates": matches > 0,
        "possible_duplicate_count": matches,
        "message": (
            "Similar active complaints may already exist at this location. "
            "Please check before submitting."
            if matches > 0
            else "No similar active complaints were found."
        ),
    }
