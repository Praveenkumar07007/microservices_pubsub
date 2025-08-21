"""
Shared utilities for microservices.

This package contains shared code, schemas, and utilities used across
multiple microservices in the system.
"""

from .kafka_client import kafka_client
from .schemas import (
    OrderCreate,
    OrderCreatedEvent,
    OrderResponse,
    OrderStatus,
    UserCreate,
    UserCreatedEvent,
    UserResponse,
)

__all__ = [
    'kafka_client',
    'OrderCreate',
    'OrderCreatedEvent',
    'OrderResponse',
    'OrderStatus',
    'UserCreate',
    'UserCreatedEvent',
    'UserResponse',
]
