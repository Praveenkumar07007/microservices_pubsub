import uuid
import pytest
from fastapi import status


def test_create_order(order_service_client):
    """Test the order creation endpoint."""
    test_order_data = {
        "user_id": "1",
        "items": [
            {"product_id": "12345", "name": "Test Product", "quantity": 1, "price": 25.99}
        ],
        "total_amount": 25.99
    }

    response = order_service_client.post("/api/orders", json=test_order_data)

    # Check response
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["user_id"] == test_order_data["user_id"]
    assert data["total_amount"] == test_order_data["total_amount"]
    assert "id" in data
    assert "status" in data
    assert data["status"] == "pending"


def test_get_order_by_id(order_service_client):
    """Test retrieving an order by ID."""
    # First create an order
    test_order_data = {
        "user_id": "2",
        "items": [
            {"product_id": "67890", "name": "Another Product", "quantity": 2, "price": 15.50}
        ],
        "total_amount": 31.00
    }

    create_response = order_service_client.post("/api/orders", json=test_order_data)
    assert create_response.status_code == status.HTTP_201_CREATED
    order_id = create_response.json()["id"]

    # Now get the order by ID
    get_response = order_service_client.get(f"/api/orders/{order_id}")

    assert get_response.status_code == status.HTTP_200_OK
    data = get_response.json()
    assert data["id"] == order_id
    assert data["user_id"] == test_order_data["user_id"]
    assert data["total_amount"] == test_order_data["total_amount"]


def test_get_nonexistent_order(order_service_client):
    """Test retrieving a non-existent order."""
    non_existent_id = str(uuid.uuid4())
    response = order_service_client.get(f"/api/orders/{non_existent_id}")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "Order not found" in response.json()["detail"]


def test_list_orders(order_service_client):
    """Test listing all orders."""
    # Create a few orders
    test_orders = [
        {
            "user_id": "3",
            "items": [{"product_id": "12345", "name": "Product 1", "quantity": 1, "price": 10.99}],
            "total_amount": 10.99
        },
        {
            "user_id": "4",
            "items": [{"product_id": "67890", "name": "Product 2", "quantity": 1, "price": 20.99}],
            "total_amount": 20.99
        }
    ]

    for order in test_orders:
        create_response = order_service_client.post("/api/orders", json=order)
        assert create_response.status_code == status.HTTP_201_CREATED

    # List all orders
    list_response = order_service_client.get("/api/orders")

    assert list_response.status_code == status.HTTP_200_OK
    data = list_response.json()
    assert len(data) >= len(test_orders)  # At least the ones we created


def test_filter_orders_by_user_id(order_service_client):
    """Test filtering orders by user_id."""
    # Create orders for a specific user
    user_id = "5"
    test_order = {
        "user_id": user_id,
        "items": [{"product_id": "12345", "name": "User 5 Product", "quantity": 1, "price": 15.99}],
        "total_amount": 15.99
    }

    create_response = order_service_client.post("/api/orders", json=test_order)
    assert create_response.status_code == status.HTTP_201_CREATED

    # Get orders for this user
    filter_response = order_service_client.get(f"/api/orders?user_id={user_id}")

    assert filter_response.status_code == status.HTTP_200_OK
    data = filter_response.json()
    assert len(data) > 0
    assert all(order["user_id"] == user_id for order in data)
