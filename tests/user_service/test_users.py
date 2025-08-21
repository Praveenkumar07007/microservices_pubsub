import pytest
from fastapi import status


def test_create_user(user_service_client):
    """Test creating a new user."""
    test_user_data = {
        "name": "Test User",
        "email": "test@example.com",
        "google_id": None,
        "picture": None
    }

    response = user_service_client.post("/api/users", json=test_user_data)

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == test_user_data["name"]
    assert data["email"] == test_user_data["email"]
    assert "id" in data


def test_create_duplicate_user(user_service_client):
    """Test that creating a user with an existing email fails."""
    test_user_data = {
        "name": "Duplicate User",
        "email": "duplicate@example.com",
        "google_id": None,
        "picture": None
    }

    # Create user first time
    first_response = user_service_client.post("/api/users", json=test_user_data)
    assert first_response.status_code == status.HTTP_201_CREATED

    # Try to create user with same email again
    second_response = user_service_client.post("/api/users", json=test_user_data)
    assert second_response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already exists" in second_response.json()["detail"]


def test_get_user_by_id(user_service_client):
    """Test retrieving a user by ID."""
    # Create a user first
    test_user_data = {
        "name": "Get User",
        "email": "get@example.com",
        "google_id": None,
        "picture": None
    }

    create_response = user_service_client.post("/api/users", json=test_user_data)
    assert create_response.status_code == status.HTTP_201_CREATED
    user_id = create_response.json()["id"]

    # Get user by ID
    get_response = user_service_client.get(f"/api/users/{user_id}")

    assert get_response.status_code == status.HTTP_200_OK
    data = get_response.json()
    assert data["id"] == user_id
    assert data["name"] == test_user_data["name"]
    assert data["email"] == test_user_data["email"]


def test_get_nonexistent_user(user_service_client):
    """Test retrieving a non-existent user."""
    # Use an ID that likely doesn't exist
    response = user_service_client.get("/api/users/9999")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"]
