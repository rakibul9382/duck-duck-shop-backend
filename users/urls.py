from django.urls import path
from . import views
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenBlacklistView,
)

urlpatterns = [
    path("api/vendor/signup/", views.VendorSignUp.as_view(), name="vendor_signup"),
    path("api/user/signup/", views.CustomerSignUp.as_view(), name="customer_signup"),
    path(
        "api/login/",
        views.CustomTokenObtainPairView.as_view(),
        name="token_obtain_pair",
    ),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/verify-otp/", views.VerifyUserView.as_view(), name="verify_otp"),
    path("api/resend-otp/", views.ResendOTPView.as_view(), name="resend_otp"),
    path(
        "api/customer-profile/",
        views.CustomerProfileView.as_view(),
        name="customer-profile",
    ),
    path(
        "api/addresses/", views.UserAddressListCreateView.as_view(), name="address-list"
    ),
    path(
        "api/addresses/<int:pk>/",
        views.UserAddressDetailView.as_view(),
        name="address-detail",
    ),
    path(
        "api/logout/", TokenBlacklistView.as_view(), name="token_blacklist"
    ),  # for delete expired token from balcklist table [python manage.py flushexpiredtokens]
    path(
        "api/change-password/",
        views.UserPasswordChange.as_view(),
        name="change_password",
    ),
    path(
        "api/forgot-password/",
        views.ForgetPasswordView.as_view(),
        name="forgot_password",
    ),
    path(
        "api/reset-password/", views.ResetPasswordView.as_view(), name="reset_password"
    ),
]
