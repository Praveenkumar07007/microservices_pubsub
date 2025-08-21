import logging
from datetime import datetime
from typing import Dict, Any

from shared_utils.kafka_client import kafka_client
from shared_utils.schemas import OrderCreatedEvent

logger = logging.getLogger(__name__)


class OrderEventProducer:
    """Producer for order-related Kafka events."""

    def __init__(self) -> None:
        self.kafka_client = kafka_client

    def publish_order_created_event(self, order_data: Dict[str, Any]) -> None:
        """
        Publish an order created event to Kafka.

        Args:
            order_data: Dictionary containing order information
        """
        try:
            event = OrderCreatedEvent(
                order_id=str(order_data['order_id']),
                user_id=order_data['user_id'],
                total_amount=order_data['total_amount'],
                items=order_data.get('items', []),
                status=order_data['status'],
                created_at=order_data.get(
                    'created_at',
                    datetime.utcnow()
                )
            )

            self.kafka_client.publish_event(
                topic="order_created",
                event_data=event.dict(),
                key=str(order_data['order_id'])
            )
            logger.info(
                "Published order_created event for order %s",
                order_data['order_id']
            )

        except Exception as e:
            logger.error(
                "Failed to publish order_created event: %s",
                str(e)
            )
            raise


order_event_producer: OrderEventProducer = OrderEventProducer()
