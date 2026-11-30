
import uuid

from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated

from .models import Department, Location, Category
from .serializers import (
    DepartmentSerializer,
    LocationSerializer,
    CategorySerializer,
)
from .permissions import IsCampusAdminOrReadOnly


class MasterDataListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsCampusAdminOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    ordering = ["name"]


class MasterDataDetailUpdateView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsCampusAdminOrReadOnly]
    lookup_field = "id"


# ---------------- DEPARTMENTS ----------------

class DepartmentListCreateView(MasterDataListCreateView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    search_fields = ["name", "code"]
    ordering_fields = ["name", "code", "created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        active = self.request.query_params.get("is_active")

        if active in ["true", "false"]:
            queryset = queryset.filter(is_active=(active == "true"))

        return queryset


class DepartmentDetailUpdateView(MasterDataDetailUpdateView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer


# ---------------- LOCATIONS ----------------

class LocationListCreateView(MasterDataListCreateView):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    search_fields = [
        "campus",
        "building",
        "block",
        "floor",
        "room",
        "location_code",
    ]
    ordering_fields = ["campus", "building", "location_code", "created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        for field in ["campus", "building", "block"]:
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})

        active = params.get("is_active")
        if active in ["true", "false"]:
            queryset = queryset.filter(is_active=(active == "true"))

        return queryset


class LocationDetailUpdateView(MasterDataDetailUpdateView):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer


# ---------------- CATEGORIES ----------------

class CategoryListCreateView(MasterDataListCreateView):
    queryset = Category.objects.select_related(
        "parent",
        "default_department",
    ).all()
    serializer_class = CategorySerializer
    search_fields = ["name", "default_department__name"]
    ordering_fields = ["name", "default_priority", "created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        active = params.get("is_active")
        if active in ["true", "false"]:
            queryset = queryset.filter(is_active=(active == "true"))

        priority = params.get("default_priority")
        valid_priorities = Category.Priority.values
        if priority in valid_priorities:
            queryset = queryset.filter(default_priority=priority)

        parent_id = params.get("parent")
        if parent_id:
            try:
                queryset = queryset.filter(parent_id=uuid.UUID(parent_id))
            except ValueError:
                queryset = queryset.none()

        department_id = params.get("default_department")
        if department_id:
            try:
                queryset = queryset.filter(
                    default_department_id=uuid.UUID(department_id)
                )
            except ValueError:
                queryset = queryset.none()

        return queryset


class CategoryDetailUpdateView(MasterDataDetailUpdateView):
    queryset = Category.objects.select_related(
        "parent",
        "default_department",
    ).all()
    serializer_class = CategorySerializer
