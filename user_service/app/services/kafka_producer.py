from typing import Dict, Any
from shared_utils.kafka_client import KafkaClient
from app.config.settings import settings
from app.core.security import create_access_token
import logging

logger = logging.getLogger(__name__)


class UserEventProducer:
    def __init__(self) -> None:
        self.kafka_client = KafkaClient(settings.KAFKA_BOOTSTRAP_SERVERS)
        self.topic = "user_events"

    def publish_user_created_event(self, user_data: Dict[str, Any]) -> None:
        try:
            user_token = create_access_token(
                data={
                    "mail": user_data["email"],
                    "user_id": user_data["user_id"]
                }
            )
            event_data = {
                "event_type": "user_created",
                "data": {
                    **user_data,
                    "access_token": user_token
                }
            }
            self.kafka_client.publish_event(
                topic=self.topic,
                event_data=event_data,
                key=str(user_data["user_id"])
            )
            logger.info(
                f"Published user creation event for {user_data['email']}"
            )
        except Exception as e:
            logger.error(
                f"Failed to publish user creation event: {str(e)}"
            )
            raise


user_event_producer = UserEventProducer()
