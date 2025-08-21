import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from app.core.database import SessionLocal
from app.models.order import Order
from shared_utils.kafka_client import kafka_client
from datetime import datetime, timedelta
import uuid

logger = logging.getLogger(__name__)


def generate_invoices() -> None:
    logger.info("Starting invoice generation job")
    db = SessionLocal()

    try:
        cutoff_date = datetime.now() - timedelta(hours=24)
        orders_to_invoice = db.query(Order).filter(
            Order.status == "delivered",
            Order.created_at >= cutoff_date
        ).all()

        logger.info(
            f"Found {len(orders_to_invoice)} delivered orders for "
            f"invoice generation"
        )

        for order in orders_to_invoice:
            try:
                invoice_id = str(uuid.uuid4())

                # Log detailed order information
                logger.info(
                    f"Processing order for invoice: ID={order.id}, "
                    f"User={order.user_id}, Amount=${order.total_amount}, "
                    f"Items={len(order.items)}"
                )

                invoice_event = {
                    'event_type': 'invoice_generated',
                    'invoice_id': invoice_id,
                    'order_id': order.id,
                    'user_id': order.user_id,
                    'amount': order.total_amount,
                    'order_items': order.items,
                    'generated_at': datetime.now().isoformat()
                }

                kafka_client.publish_event(
                    topic="invoice_generated",
                    event_data=invoice_event,
                    key=str(order.id)
                )

                logger.info(
                    f"✅ Generated invoice {invoice_id} for order "
                    f"{order.id} (User: {order.user_id}, "
                    f"Amount: ${order.total_amount})"
                )

            except Exception as e:
                logger.error(
                    f"❌ Failed to generate invoice for order "
                    f"{order.id}: {str(e)}"
                )

        if len(orders_to_invoice) == 0:
            logger.info("No delivered orders found for invoice generation")
        else:
            logger.info(
                f"✅ Invoice generation job completed. Successfully "
                f"processed {len(orders_to_invoice)} orders"
            )

    except Exception as e:
        logger.error(f"❌ Error in invoice generation job: {str(e)}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
    finally:
        db.close()


def start_background_jobs() -> None:
    scheduler = BackgroundScheduler()

    scheduler.add_job(
        generate_invoices,
        trigger=CronTrigger(minute=0),
        id="invoice_generation",
        name="Generate Invoices",
        replace_existing=True
    )

    scheduler.add_job(
        generate_invoices,
        trigger=CronTrigger(minute="*/2"),
        id="invoice_generation_test",
        name="Generate Invoices (Test)",
        replace_existing=True
    )

    scheduler.start()
    logger.info("Background job scheduler started")
