import pytest
from unittest.mock import patch
from django.core.cache import cache
from users.models import CustomUser


@pytest.mark.django_db
def test_login_success(api_client, created_user):
    response = api_client.post(
        "/api/login/",
        {"email": "verified@example.com", "password": "ValidPassword123!"},
        format="json",
    )
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


@pytest.mark.django_db
def test_login_invalid_credentials(api_client, created_user):
    response = api_client.post(
        "/api/login/",
        {"email": "verified@example.com", "password": "WrongPassword!"},
        format="json",
    )
    assert response.status_code == 401


@pytest.mark.django_db
def test_verify_otp_success(api_client):
    CustomUser.objects.create_user(
        username="otpuser@example.com",
        email="otpuser@example.com",
        password="ValidPassword123!",
        is_verify=False
    )
    cache.set("otp_otpuser@example.com", "123456", timeout=300)

    response = api_client.post(
        "/api/verify-otp/",
        {"email": "otpuser@example.com", "otp": "123456"},
        format="json",
    )
    assert response.status_code == 200
    assert response.data["message"] == "OTP verified successfully."

    user = CustomUser.objects.get(email="otpuser@example.com")
    assert user.is_verify is True


@pytest.mark.django_db
def test_verify_otp_invalid(api_client):
    CustomUser.objects.create_user(
        username="otpuser2@example.com",
        email="otpuser2@example.com",
        password="ValidPassword123!",
        is_verify=False
    )
    cache.set("otp_otpuser2@example.com", "123456", timeout=300)

    response = api_client.post(
        "/api/verify-otp/",
        {"email": "otpuser2@example.com", "otp": "654321"},
        format="json",
    )
    assert response.status_code == 400
    assert response.data["message"] == "Invalid OTP."


@pytest.mark.django_db
@patch("users.views.send_email_task.delay")
@patch("users.views.generate_otp")
def test_resend_otp_success(mock_generate_otp, mock_send_mail, api_client):
    CustomUser.objects.create_user(
        username="resend@example.com",
        email="resend@example.com",
        password="ValidPassword123!",
        is_verify=False
    )
    mock_generate_otp.return_value = "123456"

    response = api_client.post(
        "/api/resend-otp/",
        {"email": "resend@example.com"},
        format="json",
    )
    assert response.status_code == 200
    assert response.data["message"] == "OTP resent successfully."
    mock_generate_otp.assert_called_once_with("resend@example.com")
    mock_send_mail.assert_called_once()


@pytest.mark.django_db
def test_token_refresh(api_client, created_user):
    login_response = api_client.post(
        "/api/login/",
        {"email": "verified@example.com", "password": "ValidPassword123!"},
        format="json",
    )
    refresh_token = login_response.data["refresh"]

    response = api_client.post(
        "/api/token/refresh/",
        {"refresh": refresh_token},
        format="json",
    )
    assert response.status_code == 200
    assert "access" in response.data


@pytest.mark.django_db
def test_token_blacklist_logout(api_client, created_user):
    login_response = api_client.post(
        "/api/login/",
        {"email": "verified@example.com", "password": "ValidPassword123!"},
        format="json",
    )
    refresh_token = login_response.data["refresh"]

    response = api_client.post(
        "/api/logout/",
        {"refresh": refresh_token},
        format="json",
    )
    assert response.status_code == 200

    # Try using the blacklisted refresh token
    refresh_response = api_client.post(
        "/api/token/refresh/",
        {"refresh": refresh_token},
        format="json",
    )
    assert refresh_response.status_code == 401
