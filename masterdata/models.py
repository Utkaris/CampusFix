
import uuid

from django.db import models
from django.db.models import Q


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# 1. DEPARTMENT MODEL
class Department(TimeStampedModel):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=150)

    code = models.CharField(
        max_length=20,
        unique=True
    )

    coordinators = models.ManyToManyField(
        "accounts.User",
        blank=True,
        related_name="coordinated_departments"
    )

    service_hours = models.JSONField(
        default=dict,
        blank=True
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Department"
        verbose_name_plural = "Departments"

    def __str__(self):
        return f"{self.name} ({self.code})"


# 2. LOCATION MODEL
class Location(TimeStampedModel):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    campus = models.CharField(
        max_length=150,
        default="Main Campus"
    )

    building = models.CharField(
        max_length=150
    )

    block = models.CharField(
        max_length=100,
        blank=True
    )

    floor = models.CharField(
        max_length=50,
        blank=True
    )

    room = models.CharField(
        max_length=50,
        blank=True
    )

    location_code = models.CharField(
        max_length=50,
        unique=True
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["campus", "building", "block", "floor", "room"]
        verbose_name = "Location"
        verbose_name_plural = "Locations"

    def __str__(self):
        parts = [
            self.campus,
            self.building,
            self.block,
            self.floor,
            self.room,
        ]

        return " - ".join(part for part in parts if part)


# 3. CATEGORY MODEL
class Category(TimeStampedModel):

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

    name = models.CharField(
        max_length=150
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="subcategories"
    )

    default_department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="categories"
    )

    default_priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )

    evidence_required = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "parent"],
                condition=Q(parent__isnull=False),
                name="unique_subcategory_name_per_parent"
            ),
            models.UniqueConstraint(
                fields=["name"],
                condition=Q(parent__isnull=True),
                name="unique_root_category_name"
            ),
        ]
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} - {self.name}"

        return self.name

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.parent_id and self.parent_id == self.pk:
            raise ValidationError(
                {"parent": "A category cannot be its own parent."}
            )

        if self.parent and self.parent.parent_id:
            raise ValidationError(
                {"parent": "Only one level of subcategories is supported."}
            )
