from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr


class OrderStatus(str, Enum):
    """Enum representing possible order statuses."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class UserCreate(BaseModel):
    """Schema for user creation request."""
    name: str
    email: EmailStr
    google_id: Optional[str] = None
    picture: Optional[str] = None


class UserResponse(BaseModel):
    """Schema for user response data."""
    id: str
    name: str
    email: EmailStr
    google_id: Optional[str] = None
    picture: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class OrderCreate(BaseModel):
    """Schema for order creation request."""
    user_id: str
    items: List[Dict[str, Any]]
    total_amount: float


class OrderResponse(BaseModel):
    """Schema for order response data."""
    id: str
    user_id: str
    items: List[Dict[str, Any]]
    total_amount: float
    status: OrderStatus
    created_at: datetime
    updated_at: Optional[datetime] = None


class UserCreatedEvent(BaseModel):
    """Schema for user creation event message."""
    event_type: str = "user_created"
    user_id: str
    email: EmailStr
    name: str
    google_id: Optional[str] = None
    picture: Optional[str] = None
    created_at: datetime
    metadata: Dict[str, Any] = {}


class OrderCreatedEvent(BaseModel):
    """Schema for order creation event message."""
    event_type: str = "order_created"
    order_id: str
    user_id: str
    total_amount: float
    items: List[Dict[str, Any]]
    status: OrderStatus
    created_at: datetime
    metadata: Dict[str, Any] = {}
