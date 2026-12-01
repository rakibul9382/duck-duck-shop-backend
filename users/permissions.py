from rest_framework.permissions import BasePermission
from rest_framework import exceptions
from .models import VendorProfile


class IsCustomer(BasePermission):
    message = "Only customers are allowed to access this endpoint."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_customer
            and not request.user.is_vendor
        )


class IsEmailVerified(BasePermission):
    message = "Email Verification required Before Placing an Order"

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_verify:
            return True
        raise exceptions.PermissionDenied(
            {"message": self.message, "verification_required": True}
        )


class IsVendor(BasePermission):

    message = "Only vendors or administrators can access this feature."

    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.user.is_vendor or request.user.is_superuser
        )


class IsVerifiedVendor(BasePermission):

    message = "Your vendor account must be verified by an admin."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if not request.user.is_vendor:
            return False

        return (
            request.user.vendor_profile.verification_status
            == VendorProfile.VerificationStatus.VERIFIED
        )
