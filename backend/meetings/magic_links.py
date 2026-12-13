"""Deliver sign-in links through a configured TLS SMTP relay."""

import logging
import os
import smtplib
from email.message import EmailMessage
from urllib.parse import urlencode, urlsplit

from ..database import new_session
from .accounts import find_account, issue_credential

logger = logging.getLogger(__name__)


def magic_link_configured() -> bool:
    url = urlsplit(os.environ.get("MEETINGOS_PUBLIC_URL", ""))
    return bool(
        url.scheme == "https"
        and url.hostname
        and not url.username
        and not url.password
        and not url.query
        and not url.fragment
        and os.environ.get("MEETINGOS_SMTP_HOST")
        and os.environ.get("MEETINGOS_SMTP_FROM")
    )


def validate_magic_link_config() -> None:
    if any(os.environ.get(k) for k in ("MEETINGOS_SMTP_HOST", "MEETINGOS_SMTP_FROM")) and not magic_link_configured():
        raise ValueError(
            "Magic links require MEETINGOS_SMTP_HOST, MEETINGOS_SMTP_FROM and an HTTPS MEETINGOS_PUBLIC_URL."
        )
    if bool(os.environ.get("MEETINGOS_SMTP_USER")) != bool(os.environ.get("MEETINGOS_SMTP_PASSWORD")):
        raise ValueError("Configure both MEETINGOS_SMTP_USER and MEETINGOS_SMTP_PASSWORD, or neither.")
    port = int(os.environ.get("MEETINGOS_SMTP_PORT", "465"))
    if not 1 <= port <= 65535:
        raise ValueError("MEETINGOS_SMTP_PORT must be between 1 and 65535.")


def _send(recipient: str, token: str) -> None:
    public_url = os.environ["MEETINGOS_PUBLIC_URL"].rstrip("/")
    link = f"{public_url}/#{urlencode({'meetingos_signin': token})}"
    message = EmailMessage()
    message["From"] = os.environ["MEETINGOS_SMTP_FROM"]
    message["To"] = recipient
    message["Subject"] = "MeetingOS sign-in"
    message.set_content(f"Open this link to sign in to MeetingOS. It expires in 15 minutes.\n\n{link}")
    with smtplib.SMTP_SSL(
        os.environ["MEETINGOS_SMTP_HOST"], int(os.environ.get("MEETINGOS_SMTP_PORT", "465")), timeout=10
    ) as smtp:
        if username := os.environ.get("MEETINGOS_SMTP_USER"):
            smtp.login(username, os.environ["MEETINGOS_SMTP_PASSWORD"])
        smtp.send_message(message)


def send_magic_link(organization: str, email: str) -> None:
    with new_session() as db:
        user = find_account(db, organization, email)
        if user is None:
            return
        recipient = user.email
        _, raw = issue_credential(db, user.org_id, user.id, "magic")
        db.commit()
    try:
        _send(recipient, raw)
    except (OSError, smtplib.SMTPException, ValueError):
        logger.warning("Could not deliver the MeetingOS sign-in email")
