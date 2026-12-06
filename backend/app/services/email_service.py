"""Email delivery service via SMTP for verification and password resets."""
from email.message import EmailMessage
import logging
import smtplib
from typing import Dict

from app.config.settings import Settings

logger = logging.getLogger("driveease.email")


def send_email(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: str,
    settings: Settings,
) -> Dict[str, str | bool]:
    """Send an email over SMTP when configured, otherwise log cleanly."""
    if not settings.smtp_configured:
        logger.info("SMTP not configured; skipped sending '%s' to %s", subject, to_email)
        return {"sent": False, "reason": "SMTP not configured"}

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return {"sent": True, "reason": "Delivered"}
    except Exception as exc:
        logger.warning("Failed to send email to %s: %s", to_email, exc)
        return {"sent": False, "reason": str(exc)}


def send_verification_email(
    to_email: str, full_name: str, raw_token: str, settings: Settings
) -> Dict[str, str | bool]:
    """Send account email verification link."""
    verify_url = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={raw_token}"
    subject = "Verify your DriveEase email address"
    text_body = (
        f"Hi {full_name},\n\n"
        f"Welcome to DriveEase! Please verify your email by opening:\n{verify_url}\n\n"
        f"This link expires in {settings.EMAIL_VERIFICATION_EXPIRE_MINUTES // 60} hours.\n"
    )
    html_body = (
        f"<p>Hi <strong>{full_name}</strong>,</p>"
        f"<p>Welcome to <strong>DriveEase</strong>! Click the link below to verify your email:</p>"
        f"<p><a href='{verify_url}'>Verify Email Address</a></p>"
        f"<p>If the button does not work, copy this URL: {verify_url}</p>"
    )
    return send_email(to_email, subject, html_body, text_body, settings)


def send_password_reset_email(
    to_email: str, full_name: str, raw_token: str, settings: Settings
) -> Dict[str, str | bool]:
    """Send password reset link."""
    reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={raw_token}"
    subject = "Reset your DriveEase password"
    text_body = (
        f"Hi {full_name},\n\n"
        f"We received a request to reset your DriveEase password. Open:\n{reset_url}\n\n"
        f"This link expires in {settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes.\n"
        "If you did not request this, you can safely ignore this email.\n"
    )
    html_body = (
        f"<p>Hi <strong>{full_name}</strong>,</p>"
        f"<p>Click below to reset your DriveEase password (valid for "
        f"{settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes):</p>"
        f"<p><a href='{reset_url}'>Reset Password</a></p>"
        f"<p>If you did not request this, ignore this email.</p>"
    )
    return send_email(to_email, subject, html_body, text_body, settings)
