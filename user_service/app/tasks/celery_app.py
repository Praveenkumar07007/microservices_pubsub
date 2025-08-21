from celery import Celery
from app.config.settings import settings
from celery.utils.log import get_task_logger
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any


logger = get_task_logger(__name__)

celery_app = Celery(
    'app',
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=['app.tasks.celery_app']
)

# Alias for easier import
app = celery_app


@celery_app.task(name='app.tasks.celery_app.send_email_task', bind=True)  # type: ignore[misc]
def send_email_task(self: Any, subject: str, body: str, to_email: str) -> bool:
    """Send email task using SMTP"""
    try:
        if not settings.SMTP_EMAIL or not settings.SMTP_PASSWORD:
            logger.error("SMTP credentials not configured")
            return False

        msg = MIMEMultipart()
        msg['From'] = settings.SMTP_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(settings.SMTP_EMAIL, settings.SMTP_PASSWORD)
            server.send_message(msg)

        logger.info(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {str(e)}")
        return False
