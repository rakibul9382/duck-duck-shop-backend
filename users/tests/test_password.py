import pytest
from unittest.mock import patch
from django.core.cache import cache
from users.models import CustomUser

@pytest.mark.django_db
def test_change_password_success(authenticated_client, created_user):
    response = authenticated_client.put(
        "/api/change-password/",
        {
            "old_password": "ValidPassword123!",
            "new_password": "NewStrongPassword123!",
            "confirm_password": "NewStrongPassword123!"
        },
        format="json"
    )
    assert response.status_code == 200
    assert response.data["message"] == "Password updated successfully."
    
    created_user.refresh_from_db()
    assert created_user.check_password("NewStrongPassword123!")


@pytest.mark.django_db
def test_change_password_wrong_old(authenticated_client, created_user):
    response = authenticated_client.put(
        "/api/change-password/",
        {
            "old_password": "WrongPassword!",
            "new_password": "NewStrongPassword123!",
            "confirm_password": "NewStrongPassword123!"
        },
        format="json"
    )
    assert response.status_code == 400
    assert "old_password" in response.data


@pytest.mark.django_db
def test_change_password_mismatch(authenticated_client, created_user):
    response = authenticated_client.put(
        "/api/change-password/",
        {
            "old_password": "ValidPassword123!",
            "new_password": "NewStrongPassword123!",
            "confirm_password": "DifferentPassword123!"
        },
        format="json"
    )
    assert response.status_code == 400
    assert "confirm_password" in response.data


@pytest.mark.django_db
@patch("users.views.send_email_task.delay")
@patch("users.views.generate_otp")
def test_forgot_password_success(mock_generate_otp, mock_send_mail, api_client, created_user):
    mock_generate_otp.return_value = "123456"
    response = api_client.post(
        "/api/forgot-password/",
        {"email": "verified@example.com"},
        format="json"
    )
    assert response.status_code == 200
    assert "If an account with that email exists, an OTP has been sent." in response.data["message"]
    mock_generate_otp.assert_called_once_with("verified@example.com")
    mock_send_mail.assert_called_once()


@pytest.mark.django_db
@patch("users.views.send_email_task.delay")
@patch("users.views.generate_otp")
def test_forgot_password_nonexistent_email(mock_generate_otp, mock_send_mail, api_client):
    response = api_client.post(
        "/api/forgot-password/",
        {"email": "doesnotexist@example.com"},
        format="json"
    )
    assert response.status_code == 200 # Should not expose if email exists
    assert "If an account with that email exists, an OTP has been sent." in response.data["message"]
    mock_generate_otp.assert_not_called()
    mock_send_mail.assert_not_called()


@pytest.mark.django_db
def test_reset_password_success(api_client, created_user):
    # Setup OTP in cache
    cache.set(f"otp_{created_user.email}", "123456", timeout=300)
    
    response = api_client.post(
        "/api/reset-password/",
        {
            "email": created_user.email,
            "otp": "123456",
            "new_password": "ResetPassword123!",
            "confirm_password": "ResetPassword123!"
        },
        format="json"
    )
    assert response.status_code == 200
    assert response.data["message"] == "Password reset successfully."
    
    created_user.refresh_from_db()
    assert created_user.check_password("ResetPassword123!")
    assert cache.get(f"otp_{created_user.email}") is None


@pytest.mark.django_db
def test_reset_password_invalid_otp(api_client, created_user):
    cache.set(f"otp_{created_user.email}", "123456", timeout=300)
    
    response = api_client.post(
        "/api/reset-password/",
        {
            "email": created_user.email,
            "otp": "654321",
            "new_password": "ResetPassword123!",
            "confirm_password": "ResetPassword123!"
        },
        format="json"
    )
    assert response.status_code == 400
    assert "otp" in response.data # Because OTP validation happens in serializer
