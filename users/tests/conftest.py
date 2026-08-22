import pytest
from rest_framework.test import APIClient
from users.models import VendorProfile
from django.core.files.uploadedfile import SimpleUploadedFile

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def customer_signup_data():
    return {
        "first_name": "Test",
        "last_name": "Customer",
        "email": "customer@example.com",
        "password": "StrongPassword123!",
        "confirm_password": "StrongPassword123!",
        "phone_number": "9876543210",
    }



@pytest.fixture
def vendor_signup_data():
    fake_proof = SimpleUploadedFile(
        name="dummy_proof.jpg",
        content=b"fake image data",
        content_type="image/jpeg"
    )
    return {
        'email': "John@gmail.com",
        'password': "john456@7894556",
        'first_name': "John",
        'last_name': "Wick",
        'confirm_password': "john456@7894556",
        'phone_number': "9867845895",
        "business_name": "John_shop",
        'gst_number': "IPGHTY478455",
        'business_category': VendorProfile.BusinessCategory.BABY,
        'address': "Tamluk",
        "address_proof": fake_proof,
    }

@pytest.fixture
def created_user():
    from users.models import CustomUser
    user = CustomUser.objects.create_user(
        username="verified@example.com",
        email="verified@example.com",
        password="ValidPassword123!",
        first_name="Verified",
        last_name="User",
    )
    user.is_verify = True
    user.save()
    return user

@pytest.fixture
def authenticated_client(api_client, created_user):
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(created_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client