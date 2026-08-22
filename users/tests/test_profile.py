import pytest

@pytest.mark.django_db
def test_get_user_profile(authenticated_client, created_user):
    response = authenticated_client.get("/api/profile/")
    assert response.status_code == 200
    assert response.data["email"] == created_user.email
    assert response.data["full_name"] == created_user.full_name


@pytest.mark.django_db
def test_update_user_profile(authenticated_client, created_user):
    update_data = {
        "first_name": "UpdatedName",
        "last_name": "UpdatedLastName"
    }
    response = authenticated_client.patch(
        "/api/profile/",
        update_data,
        format="json"
    )
    assert response.status_code == 200
    assert response.data["full_name"] == "UpdatedName UpdatedLastName"
    
    created_user.refresh_from_db()
    assert created_user.first_name == "UpdatedName"
    assert created_user.last_name == "UpdatedLastName"


@pytest.mark.django_db
def test_get_profile_unauthenticated(api_client):
    response = api_client.get("/api/profile/")
    assert response.status_code == 401
