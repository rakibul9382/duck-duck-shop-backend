import pytest
from unittest.mock import patch
from users.models import CustomUser, CustomerProfile


@pytest.mark.django_db
@patch("users.views.send_email_task.delay")
@patch("users.views.generate_otp")
def test_customer_signup_success(mock_generate_otp, mock_send_mail, api_client, customer_signup_data):
    mock_generate_otp.return_value = "123456"
    response = api_client.post(
        "/api/user/signup/",
        data=customer_signup_data,
        format="json",
    )
    assert response.status_code == 201
    assert response.data["message"] == "Customer created successfully"
    user = CustomUser.objects.get(
        email=customer_signup_data["email"]
    )
    assert user.first_name == "Test"
    assert user.last_name == "Customer"
    assert user.is_vendor is False
    assert user.is_customer is True

    assert user.username == customer_signup_data['email']
    assert user.check_password(customer_signup_data['password'])

    assert CustomerProfile.objects.filter(user=user).exists()
    mock_generate_otp.assert_called_once_with(customer_signup_data["email"])
    mock_send_mail.assert_called_once()

    assert "password" not in response.data["data"]
    assert "confirm_password" not in response.data["data"]



@pytest.mark.django_db
def test_customer_signup_without_email(api_client, customer_signup_data):
    customer_signup_data.pop('email')
    response = api_client.post(
        "/api/user/signup/",
        customer_signup_data,
        format='json',
    )
    assert response.status_code == 400
    assert 'email' in response.data['errors']


@pytest.mark.django_db
def test_customer_signup_with_blank_email(api_client, customer_signup_data):
    customer_signup_data['email'] = ""
    response = api_client.post(
        "/api/user/signup/",
        customer_signup_data,
        format='json',
    )
    assert response.status_code == 400
    assert 'email' in response.data['errors']


@pytest.mark.django_db
def test_customer_signup_password_mismatch(
    api_client,
    customer_signup_data,
):
    customer_signup_data["confirm_password"] = "DifferentPassword123!"

    response = api_client.post(
        "/api/user/signup/",
        customer_signup_data,
        format="json",
    )

    assert response.status_code == 400

    assert (
        response.data["errors"]["confirm_password"]
        == ["Confirm password does not match."]
    )


@pytest.mark.django_db
def test_customer_signup_weak_password(
    api_client,
    customer_signup_data,
):
    customer_signup_data["password"] = "123"
    customer_signup_data["confirm_password"] = "123"

    response = api_client.post(
        "/api/user/signup/",
        customer_signup_data,
        format="json",
    )

    assert response.status_code == 400
    assert "password" in response.data["errors"]


@pytest.mark.django_db
def test_customer_signup_duplicate_email(api_client, customer_signup_data):
    CustomUser.objects.create_user(
        username=customer_signup_data['email'],
        email=customer_signup_data['email'],
        password="secret123",
    )

    response = api_client.post(
        "/api/user/signup/",
        customer_signup_data,
        format='json',
    )

    assert response.status_code == 400
    assert 'email' in response.data["errors"]


@pytest.mark.django_db
def test_customer_signup_invalid_phone_number(
    api_client,
    customer_signup_data,
):
    customer_signup_data["phone_number"] = "abc"

    response = api_client.post(
        "/api/user/signup/",
        customer_signup_data,
        format="json",
    )

    assert response.status_code == 400
    assert "phone_number" in response.data["errors"]


