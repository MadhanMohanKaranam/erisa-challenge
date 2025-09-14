import logging
from threading import Thread
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)


def _send_welcome_email_sync(user):
    subject = "Welcome to ERISA Claims!"
    body = (
        f"Hi {user.username},\n\n"
        "Welcome to ERISA Claims. Your account has been created successfully.\n\n"
        "Regards,\nERISA Claims Team"
    )
    try:
        # Use fail_silently=False to catch and log exceptions
        send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
    except Exception as e:
        logger.exception("Failed to send welcome email to %s: %s", user.email, e)


def send_welcome_email(user):
    """Fire-and-forget welcome email so signup flow doesn't block.

    Spawns a short-lived thread to send the email.
    """
    if not getattr(user, "email", None):
        return
    try:
        Thread(target=_send_welcome_email_sync, args=(user,), daemon=True).start()
    except Exception as e:
        logger.exception("Failed to enqueue welcome email: %s", e)

