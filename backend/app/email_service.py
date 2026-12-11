import smtplib
import ssl
from email.message import EmailMessage

from fastapi import HTTPException, status

from app.config import settings


def ensure_email_delivery_configured() -> None:
    if not settings.smtp_host or not settings.smtp_from_email:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verification is not configured. Set the SMTP settings.",
        )

    if bool(settings.smtp_username) != bool(settings.smtp_password):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP username and password must both be configured.",
        )


def send_verification_code(recipient: str, code: str) -> None:
    ensure_email_delivery_configured()
    smtp_host = settings.smtp_host
    sender = settings.smtp_from_email
    if not smtp_host or not sender:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verification is not configured. Set the SMTP settings.",
        )

    message = EmailMessage()
    message["Subject"] = "Your Daymark verification code"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        "Use this code to verify your Daymark account:\n\n"
        f"{code}\n\n"
        "This code expires in 10 minutes. If you did not request it, you can "
        "ignore this email."
    )

    try:
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(
                smtp_host,
                settings.smtp_port,
                timeout=10,
                context=ssl.create_default_context(),
            ) as server:
                _send_message(server, message)
        else:
            with smtplib.SMTP(
                smtp_host,
                settings.smtp_port,
                timeout=10,
            ) as server:
                server.ehlo()
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
                _send_message(server, message)
    except (OSError, smtplib.SMTPException, ssl.SSLError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not send the verification email. Check SMTP settings and try again.",
        ) from exc


def _send_message(server: smtplib.SMTP, message: EmailMessage) -> None:
    if settings.smtp_username and settings.smtp_password:
        server.login(settings.smtp_username, settings.smtp_password)
    server.send_message(message)
