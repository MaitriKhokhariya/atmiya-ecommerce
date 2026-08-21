from rest_framework import permissions
from apps.accounts.models import User

class IsPlatformAdmin(permissions.BasePermission):
    """
    Allows access only to superusers, staff, or users with role ADMIN.
    """
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superuser or request.user.is_staff or request.user.is_platform_admin)
        )


class IsVendor(permissions.BasePermission):
    """
    Allows access only to authenticated users with role VENDOR.
    """
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_vendor
        )


class IsCustomer(permissions.BasePermission):
    """
    Allows access only to authenticated customers.
    """
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_customer
        )
