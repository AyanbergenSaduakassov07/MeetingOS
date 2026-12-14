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
    url = urlsplit(os.environ.get("SAIDKEEP_PUBLIC_URL", ""))
    return bool(
        url.scheme == "https"
        and url.hostname
        and not url.username
        and not url.password
        and not url.query
        and not url.fragment
        and os.environ.get("SAIDKEEP_SMTP_HOST")
        and os.environ.get("SAIDKEEP_SMTP_FROM")
    )


def validate_magic_link_config() -> None:
    if any(os.environ.get(k) for k in ("SAIDKEEP_SMTP_HOST", "SAIDKEEP_SMTP_FROM")) and not magic_link_configured():
        raise ValueError("Magic links require SAIDKEEP_SMTP_HOST, SAIDKEEP_SMTP_FROM and an HTTPS SAIDKEEP_PUBLIC_URL.")
    if bool(os.environ.get("SAIDKEEP_SMTP_USER")) != bool(os.environ.get("SAIDKEEP_SMTP_PASSWORD")):
        raise ValueError("Configure both SAIDKEEP_SMTP_USER and SAIDKEEP_SMTP_PASSWORD, or neither.")
    port = int(os.environ.get("SAIDKEEP_SMTP_PORT", "465"))
    if not 1 <= port <= 65535:
        raise ValueError("SAIDKEEP_SMTP_PORT must be between 1 and 65535.")


def _send(recipient: str, token: str) -> None:
    public_url = os.environ["SAIDKEEP_PUBLIC_URL"].rstrip("/")
    link = f"{public_url}/#{urlencode({'saidkeep_signin': token})}"
    message = EmailMessage()
    message["From"] = os.environ["SAIDKEEP_SMTP_FROM"]
    message["To"] = recipient
    message["Subject"] = "Saidkeep sign-in"
    message.set_content(f"Open this link to sign in to Saidkeep. It expires in 15 minutes.\n\n{link}")
    with smtplib.SMTP_SSL(
        os.environ["SAIDKEEP_SMTP_HOST"], int(os.environ.get("SAIDKEEP_SMTP_PORT", "465")), timeout=10
    ) as smtp:
        if username := os.environ.get("SAIDKEEP_SMTP_USER"):
            smtp.login(username, os.environ["SAIDKEEP_SMTP_PASSWORD"])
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
        logger.warning("Could not deliver the Saidkeep sign-in email")
