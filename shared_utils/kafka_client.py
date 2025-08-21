import json
import logging
import os
import time
from datetime import datetime
from typing import Any, Callable, Dict, Optional

from confluent_kafka import Consumer, KafkaError, Producer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DateTimeEncoder(json.JSONEncoder):
    """JSON encoder that handles datetime objects."""

    def default(self, obj: Any) -> Any:
        """Convert datetime objects to ISO format strings."""
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


class KafkaClient:
    """Client for interacting with Kafka message broker."""

    def __init__(self, bootstrap_servers: Optional[str] = None):
        """
        Initialize Kafka client.

        Args:
            bootstrap_servers: Kafka broker addresses. If not provided,
                             uses KAFKA_BOOTSTRAP_SERVERS env var or default.
        """
        self.bootstrap_servers = bootstrap_servers or os.getenv(
            "KAFKA_BOOTSTRAP_SERVERS",
            "localhost:9092"
        )
        self.producer = None

    def get_producer(self) -> Producer:
        """
        Get or create a Kafka producer instance with retry logic.

        Returns:
            Producer: Configured Kafka producer
        """
        if not self.producer:
            max_retries = 5
            retry_delay = 2

            for attempt in range(max_retries):
                try:
                    self.producer = Producer({
                        'bootstrap.servers': self.bootstrap_servers,
                        'acks': 'all',
                        'retries': 3,
                        'delivery.timeout.ms': 60000,
                        'request.timeout.ms': 30000,
                    })
                    logger.info(
                        "Successfully connected to Kafka at %s",
                        self.bootstrap_servers
                    )
                    break
                except Exception as e:
                    if attempt < max_retries - 1:
                        logger.warning(
                            "Failed to connect to Kafka (attempt %d/%d): %s. "
                            "Retrying in %d seconds...",
                            attempt + 1, max_retries, str(e), retry_delay
                        )
                        time.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                    else:
                        logger.error(
                            "Failed to connect to Kafka after %d attempts: %s",
                            max_retries, str(e)
                        )
                        raise
        return self.producer

    def publish_event(
        self,
        topic: str,
        event_data: Dict[str, Any],
        key: Optional[str] = None
    ) -> None:
        """
        Publish an event to a Kafka topic.

        Args:
            topic: Kafka topic to publish to
            event_data: Event data to publish
            key: Optional message key
        """
        try:
            encoded_data = json.dumps(
                event_data,
                cls=DateTimeEncoder
            ).encode('utf-8')

            producer = self.get_producer()
            producer.produce(
                topic=topic,
                value=encoded_data,
                key=key.encode('utf-8') if key else None,
                on_delivery=self._delivery_callback
            )
            producer.flush()

        except Exception as e:
            logger.error("Failed to publish event: %s", str(e))
            raise

    def consume_messages(
        self,
        topic: str,
        message_handler: Callable[[Any], None],
        group_id: Optional[str] = None
    ) -> None:
        """
        Consume messages from a Kafka topic with retry logic.

        Args:
            topic: Kafka topic to consume from
            message_handler: Callback function to handle messages
            group_id: Optional consumer group ID
        """
        max_retries = 5
        retry_delay = 2

        for attempt in range(max_retries):
            try:
                consumer = Consumer({
                    'bootstrap.servers': self.bootstrap_servers,
                    'group.id': group_id or f"{topic}_consumer_group",
                    'auto.offset.reset': 'earliest',
                    'enable.auto.commit': True,
                    'session.timeout.ms': 30000,
                    'heartbeat.interval.ms': 10000,
                })

                consumer.subscribe([topic])
                logger.info("Started consuming from topic: %s", topic)

                while True:
                    msg = consumer.poll(timeout=1.0)
                    if msg is None:
                        continue
                    if msg.error():
                        if msg.error().code() == KafkaError._PARTITION_EOF:
                            continue
                        logger.error("Consumer error: %s", msg.error())
                        break

                    try:
                        value = json.loads(msg.value().decode('utf-8'))
                        message_handler(value)
                    except Exception as e:
                        logger.error(
                            "Error processing message: %s",
                            str(e)
                        )

            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(
                        "Failed to start consumer (attempt %d/%d): %s. "
                        "Retrying in %d seconds...",
                        attempt + 1, max_retries, str(e), retry_delay
                    )
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    logger.error(
                        "Failed to start consumer after %d attempts: %s",
                        max_retries, str(e)
                    )
                    raise
            finally:
                try:
                    consumer.close()
                except Exception:
                    pass

    def _delivery_callback(
        self,
        err: Optional[KafkaError],
        msg: Any
    ) -> None:
        """Handle delivery reports from Kafka producer."""
        if err:
            logger.error(
                'Message delivery failed: %s',
                str(err)
            )
        else:
            logger.debug(
                'Message delivered to %s [%d] at offset %d',
                msg.topic(),
                msg.partition(),
                msg.offset()
            )


# Global Kafka client instance
kafka_client = KafkaClient()
