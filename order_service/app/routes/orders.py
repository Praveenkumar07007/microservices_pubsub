import logging
import uuid
from datetime import datetime
from typing import List, Optional, cast

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.order import Order, UserReference
from app.services.kafka_producer import order_event_producer  # type: ignore[attr-defined]
from shared_utils.schemas import OrderCreate, OrderResponse

logger = logging.getLogger(__name__)


router = APIRouter()


@router.post(
    "/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db)
) -> OrderResponse:
    """
    Create a new order for a user.

    If the user reference doesn't exist, it will be auto-created.
    The order will be published to Kafka for further processing.
    """
    try:
        logger.info(
            "Creating order for user_id: %s, total_amount: %s",
            order_data.user_id,
            order_data.total_amount
        )

        # Check if user exists, if not auto-create user reference
        user_ref = db.query(UserReference).filter(
            UserReference.user_id == order_data.user_id
        ).first()

        if not user_ref:
            user_ref = UserReference(
                id=str(uuid.uuid4()),
                user_id=order_data.user_id,
                email=f"user{order_data.user_id}@auto-generated.com",
                name=f"Auto User {order_data.user_id}"
            )
            db.add(user_ref)

        # Create the order
        order = Order(
            id=str(uuid.uuid4()),
            user_id=order_data.user_id,
            items=order_data.items,
            total_amount=order_data.total_amount,
            status="pending",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(order)
        db.commit()
        db.refresh(order)

        # Publish order created event
        order_dict = {
            'order_id': order.id,
            'user_id': order.user_id,
            'items': order.items,
            'total_amount': order.total_amount,
            'status': order.status,
            'created_at': order.created_at.isoformat()
        }
        order_event_producer.publish_order_created_event(order_dict)

        return OrderResponse(
            id=order.id,
            user_id=order.user_id,
            items=order.items,
            total_amount=order.total_amount,
            status=order.status,
            created_at=order.created_at,
            updated_at=order.updated_at
        )

    except Exception as e:
        logger.error("Failed to create order: %s", str(e))
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create order: {str(e)}"
        )


@router.get(
    "/orders/{order_id}",
    response_model=OrderResponse
)
async def get_order(
    order_id: str,
    db: Session = Depends(get_db)
) -> OrderResponse:
    """Get an order by its ID."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    return cast(OrderResponse, order)


@router.get(
    "/orders",
    response_model=List[OrderResponse]
)
async def list_orders(
    user_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
) -> List[OrderResponse]:
    """
    List all orders with optional filtering by user_id and status.
    """
    query = db.query(Order)

    if user_id:
        query = query.filter(Order.user_id == user_id)
    if status:
        query = query.filter(Order.status == status)

    return cast(List[OrderResponse], query.all())
