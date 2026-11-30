from django.contrib import admin

from .models import Department, Location, Category


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active", "created_at")
    search_fields = ("name", "code")
    list_filter = ("is_active",)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = (
        "location_code",
        "campus",
        "building",
        "block",
        "floor",
        "room",
        "is_active",
    )
    search_fields = (
        "location_code",
        "campus",
        "building",
        "room",
    )
    list_filter = ("campus", "building", "is_active")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "parent",
        "default_department",
        "default_priority",
        "evidence_required",
        "is_active",
    )
    search_fields = ("name",)
    list_filter = (
        "default_priority",
        "evidence_required",
        "is_active",
    )
