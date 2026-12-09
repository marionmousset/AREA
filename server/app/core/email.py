import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import Settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    pass


def send_confirmation_email(settings: Settings, recipient: str, link: str) -> None:
    if not settings.smtp_host:
        raise EmailDeliveryError("SMTP is not configured.")

    username = settings.smtp_username
    password = settings.smtp_password.get_secret_value()
    if bool(username) != bool(password):
        raise EmailDeliveryError("SMTP credentials are incomplete.")

    message = EmailMessage()
    message["Subject"] = "Confirm your AREA account"
    message["From"] = settings.email_from
    message["To"] = recipient
    message.set_content(
        "Confirm your AREA account by opening this link:\n\n"
        f"{link}\n\n"
        "This link expires in 24 hours. If you did not create this account, ignore this email."
    )

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.ehlo()
            if settings.smtp_starttls:
                smtp.starttls(context=ssl.create_default_context())
                smtp.ehlo()
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Could not deliver account confirmation email")
        raise EmailDeliveryError("Could not deliver confirmation email.") from None
