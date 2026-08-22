import pytest
from unittest.mock import patch
from users.models import VendorProfile, CustomUser
from django.core.files.uploadedfile import SimpleUploadedFile


@pytest.mark.django_db
@patch("users.views.send_email_task.delay")
def test_vendor_signup_successful(mock_send_mail, api_client, vendor_signup_data):


    response = api_client.post(
            "/api/vendor/signup/",
            data=vendor_signup_data,
            format="multipart",
        )
    print("\n=== DEBUG INFO ===")
    print(response.data)  # <--- This will print the actual validation errors!
    print("==================\n")
    assert response.status_code == 201
    assert response.data["message"] == "Vendor created successfully"
    user = CustomUser.objects.get(
        email=vendor_signup_data["email"]
    )
    assert user.first_name == "John"
    assert user.last_name == "Wick"
    assert user.is_vendor is True
    assert user.is_customer is True
    assert user.check_password(vendor_signup_data['password'])

    profile = VendorProfile.objects.get(user=user)
    assert profile.address_proof.name.startswith("address_proofs/")
    mock_send_mail.assert_called_once()

    assert response.data["data"]['email'] == vendor_signup_data['email']


@pytest.mark.django_db
def test_vendor_signup_password_mismatch(api_client, vendor_signup_data):
    vendor_signup_data["confirm_password"] = "Islam@2001"

    response = api_client.post(
            "/api/vendor/signup/",
            data=vendor_signup_data,
            format="multipart",
        )
    print("\n=== DEBUG INFO ===")
    print(response.data)  # <--- This will print the actual validation errors!
    print("==================\n")
    assert response.status_code == 400
    assert (
            response.data["errors"]["confirm_password"]
            == ["Confirm password does not match."]
        )

    assert response.data['message'] == "Vendor creation failed"


@pytest.mark.django_db
def test_vendor_signup_without_email(api_client, vendor_signup_data):
    vendor_signup_data.pop('email')

    response = api_client.post(
            "/api/vendor/signup/",
            data=vendor_signup_data,
            format="multipart",
        )
    assert response.status_code == 400
    assert 'email' in response.data['errors']
    assert response.data['message'] == "Vendor creation failed"


@pytest.mark.django_db
def test_customer_signup_with_blank_email(api_client, vendor_signup_data):
    vendor_signup_data['email'] = ""

    response = api_client.post(
            "/api/vendor/signup/",
            data=vendor_signup_data,
            format="multipart",
        )
    assert response.status_code == 400
    assert 'email' in response.data['errors']


@pytest.mark.django_db
def test_customer_signup_weak_password(
    api_client,
    vendor_signup_data,
):
    vendor_signup_data["password"] = "123"
    vendor_signup_data["confirm_password"] = "123"

    response = api_client.post(
            "/api/vendor/signup/",
            data=vendor_signup_data,
            format="multipart",
        )

    assert response.status_code == 400
    assert "password" in response.data["errors"]


@pytest.mark.django_db
def test_customer_signup_duplicate_email(api_client, vendor_signup_data):
    CustomUser.objects.create_user(
        username=vendor_signup_data['email'],
        email=vendor_signup_data['email'],
        password="secret123",
    )

    response = api_client.post(
            "/api/vendor/signup/",
            data=vendor_signup_data,
            format="multipart",
        )

    assert response.status_code == 400
    assert 'email' in response.data["errors"]


@pytest.mark.django_db
def test_customer_signup_invalid_phone_number(
    api_client,
    vendor_signup_data,
):
    vendor_signup_data["phone_number"] = "abc"

    response = api_client.post(
            "/api/vendor/signup/",
            data=vendor_signup_data,
            format="multipart",
        )

    assert response.status_code == 400
    assert "phone_number" in response.data["errors"]


@pytest.mark.django_db
def test_customer_signup_wrong_business_category(
    api_client,
    vendor_signup_data,
):
    vendor_signup_data["business_category"] = "abc"

    response = api_client.post(
        "/api/vendor/signup/",
        vendor_signup_data,
        format="multipart",
    )
    print("\n=== DEBUG INFO ===")
    print(response.data)  # <--- This will print the actual validation errors!
    print("==================\n")

    assert response.status_code == 400
    assert "business_category" in response.data["errors"]


@pytest.mark.django_db
def test_customer_signup_empty_business_category(
    api_client,
    vendor_signup_data,
):
    vendor_signup_data.pop('business_category')
    response = api_client.post(
        "/api/vendor/signup/",
        vendor_signup_data,
        format="multipart",
    )
    print("\n=== DEBUG INFO ===")
    print(response.data)  # <--- This will print the actual validation errors!
    print("==================\n")

    assert response.status_code == 400
    assert "business_category" in response.data["errors"]


@pytest.mark.django_db
def test_customer_signup_without_gst(
    api_client,
    vendor_signup_data,
):
    vendor_signup_data.pop('gst_number')

    response = api_client.post(
        "/api/vendor/signup/",
        vendor_signup_data,
        format="multipart",
    )
    print("\n=== DEBUG INFO ===")
    print(response.data)  # <--- This will print the actual validation errors!
    print("==================\n")

    assert response.status_code == 400
    assert "gst_number" in response.data["errors"]
