import logging
from typing import Any

from app.core.database import SessionLocal
from app.models.order import UserReference
from shared_utils.kafka_client import kafka_client

logger = logging.getLogger(__name__)


def handle_user_created_event(message: Any) -> None:
    """
    Handle user creation events from Kafka.

    Creates or updates user references in the order service database
    to maintain user data consistency across services.

    Args:
        message: Kafka message containing user data
    """
    try:
        event_data = message.value
        logger.info(
            "Processing user_created event for user: %s",
            event_data['user_id']
        )

        db = SessionLocal()
        try:
            existing_ref = db.query(UserReference).filter(
                UserReference.user_id == event_data['user_id']
            ).first()

            if not existing_ref:
                user_ref = UserReference(
                    id=event_data['user_id'],
                    user_id=event_data['user_id'],
                    email=event_data['email'],
                    name=event_data['name']
                )
                db.add(user_ref)
                db.commit()
                logger.info(
                    "Created user reference for user: %s",
                    event_data['user_id']
                )
            else:
                logger.info(
                    "User reference already exists for user: %s",
                    event_data['user_id']
                )
        finally:
            db.close()
    except Exception as e:
        logger.error(
            "Failed to process user_created event: %s",
            str(e)
        )


def start_consumer() -> None:
    """Start the Kafka consumer for user events."""
    logger.info("Starting Kafka consumer for user events...")
    kafka_client.consume_messages(
        "user_events",
        handle_user_created_event
    )
