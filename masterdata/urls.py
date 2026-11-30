
from django.urls import path

from .views import (
    DepartmentListCreateView,
    DepartmentDetailUpdateView,
    LocationListCreateView,
    LocationDetailUpdateView,
    CategoryListCreateView,
    CategoryDetailUpdateView,
)

urlpatterns = [
    # Departments
    path("departments/", DepartmentListCreateView.as_view(), name="department-list"),
    path("departments/<uuid:id>/", DepartmentDetailUpdateView.as_view(), name="department-detail"),

    # Locations
    path("locations/", LocationListCreateView.as_view(), name="location-list"),
    path("locations/<uuid:id>/", LocationDetailUpdateView.as_view(), name="location-detail"),

    # Categories
    path("categories/", CategoryListCreateView.as_view(), name="category-list"),
    path("categories/<uuid:id>/", CategoryDetailUpdateView.as_view(), name="category-detail"),
]
