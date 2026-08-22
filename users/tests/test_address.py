import pytest
from users.models import UserAddress, CustomUser

@pytest.fixture
def address_data():
    return {
        "full_name": "Test User",
        "phone_number": "+919876543210",
        "address_line1": "123 Main St",
        "city": "Metropolis",
        "state": "NY",
        "country": "USA",
        "postal_code": "10001"
    }

@pytest.mark.django_db
def test_create_address(authenticated_client, created_user, address_data):
    response = authenticated_client.post(
        "/api/addresses/",
        address_data,
        format="json"
    )
    print("ADDRESS VALIDATION ERROR:", response.data)
    assert response.status_code == 201
    assert response.data["address_line1"] == address_data["address_line1"]
    assert UserAddress.objects.filter(user=created_user).count() == 1


@pytest.mark.django_db
def test_list_addresses(authenticated_client, created_user, address_data):
    UserAddress.objects.create(user=created_user, **address_data)
    
    # Create another user and address to ensure isolation
    other_user = CustomUser.objects.create_user(
        username="other@example.com",
        email="other@example.com",
        password="ValidPassword123!"
    )
    UserAddress.objects.create(
        user=other_user,
        full_name="Other User",
        phone_number="+919876543210",
        address_line1="456 Other St",
        city="OtherCity",
        state="CA",
        country="USA",
        postal_code="90210"
    )

    response = authenticated_client.get("/api/addresses/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["address_line1"] == "123 Main St"


@pytest.mark.django_db
def test_retrieve_address(authenticated_client, created_user, address_data):
    address = UserAddress.objects.create(user=created_user, **address_data)
    
    response = authenticated_client.get(f"/api/addresses/{address.id}/")
    assert response.status_code == 200
    assert response.data["address_line1"] == "123 Main St"


@pytest.mark.django_db
def test_retrieve_address_unauthorized(authenticated_client, created_user):
    # Try to access another user's address
    other_user = CustomUser.objects.create_user(
        username="other@example.com",
        email="other@example.com",
        password="ValidPassword123!"
    )
    other_address = UserAddress.objects.create(
        user=other_user,
        full_name="Other User",
        phone_number="+919876543210",
        address_line1="456 Other St",
        city="OtherCity",
        state="CA",
        country="USA",
        postal_code="90210"
    )

    response = authenticated_client.get(f"/api/addresses/{other_address.id}/")
    assert response.status_code == 404 # Should be 404 since queryset is filtered by user


@pytest.mark.django_db
def test_update_address(authenticated_client, created_user, address_data):
    address = UserAddress.objects.create(user=created_user, **address_data)
    
    update_data = {"address_line1": "789 Updated St"}
    response = authenticated_client.patch(
        f"/api/addresses/{address.id}/",
        update_data,
        format="json"
    )
    assert response.status_code == 200
    assert response.data["address_line1"] == "789 Updated St"
    
    address.refresh_from_db()
    assert address.address_line1 == "789 Updated St"


@pytest.mark.django_db
def test_delete_address(authenticated_client, created_user, address_data):
    address = UserAddress.objects.create(user=created_user, **address_data)
    
    response = authenticated_client.delete(f"/api/addresses/{address.id}/")
    assert response.status_code == 204
    assert UserAddress.objects.filter(user=created_user).count() == 0
