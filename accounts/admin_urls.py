from django.urls import path

from .admin_views import (
    UserListView,
    UserDetailView,
    UserUpdateView,
    UpdateUserRoleView,
    UpdateUserStatusView,
)

urlpatterns = [
    path("", UserListView.as_view(), name="user-list"),
    path("<uuid:id>/", UserDetailView.as_view(), name="user-detail"),
    path("<uuid:id>/update/", UserUpdateView.as_view(), name="user-update"),
    path("<uuid:id>/role/", UpdateUserRoleView.as_view(), name="user-role"),
    path("<uuid:id>/status/", UpdateUserStatusView.as_view(), name="user-status"),
]