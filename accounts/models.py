
import uuid

from django.db import models
from django.contrib.auth.models import AbstractUser

from .managers import UserManager


class User(AbstractUser):

    class UserType(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        FACULTY = "FACULTY", "Faculty"
        STAFF = "STAFF", "Staff"
        TECHNICIAN = "TECHNICIAN", "Technician"
        DEPARTMENT_COORDINATOR = (
            "DEPARTMENT_COORDINATOR",
            "Department Coordinator"
        )
        CAMPUS_ADMIN = "CAMPUS_ADMIN", "Campus Administrator"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    username = None
    email = None

    full_name = models.CharField(
        max_length=150
    )

    phone = models.CharField(
        max_length=15,
        blank=True
    )

    user_type = models.CharField(
        max_length=40,
        choices=UserType.choices,
        default=UserType.STUDENT
    )

    employee_student_id = models.CharField(
        max_length=50,
        unique=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "employee_student_id"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    def __str__(self):
        return self.employee_student_id
