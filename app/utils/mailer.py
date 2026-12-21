"""Tiny SMTP mailer (standard library only).

Configure with environment variables (e.g. in .env or on Render):

    MAIL_SERVER=smtp.gmail.com
    MAIL_PORT=587
    MAIL_USERNAME=you@gmail.com
    MAIL_PASSWORD=<Gmail app password>
    MAIL_SENDER="Wonderful Crown <you@gmail.com>"   (optional)

Render's free plan blocks SMTP ports, so you can instead send through
Brevo's HTTPS API (free tier: 300 emails/day) — no SMTP needed:

    BREVO_API_KEY=<key from brevo.com → SMTP & API → API keys>
    MAIL_SENDER="Wonderful Crown <a-verified-sender@yourdomain.com>"

Brevo is used when BREVO_API_KEY is set, otherwise SMTP. If neither is
configured, emails are written to the server log (handy for local dev).
"""

import json
import smtplib
import urllib.request
from email.utils import parseaddr
import ssl
import threading
from email.message import EmailMessage

from flask import current_app


def mail_configured(app=None):
    app = app or current_app
    return bool(
        app.config.get("BREVO_API_KEY")
        or (app.config.get("MAIL_SERVER") and app.config.get("MAIL_USERNAME"))
    )


def _send_brevo(app, to, subject, text, html):
    name, address = parseaddr(app.config.get("MAIL_SENDER") or "")
    payload = {
        "sender": {"name": name or "Wonderful Crown", "email": address},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": text,
    }
    if html:
        payload["htmlContent"] = html

    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "api-key": app.config["BREVO_API_KEY"],
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            app.logger.info("Sent email to %s via Brevo (%s)", to, resp.status)
    except Exception:
        app.logger.exception("Brevo could not send email to %s", to)


def _send(app, msg):
    cfg = app.config
    try:
        port = int(cfg.get("MAIL_PORT") or 587)
        context = ssl.create_default_context()
        if port == 465:
            server = smtplib.SMTP_SSL(cfg["MAIL_SERVER"], port, context=context, timeout=20)
        else:
            server = smtplib.SMTP(cfg["MAIL_SERVER"], port, timeout=20)
            server.starttls(context=context)
        with server:
            server.login(cfg["MAIL_USERNAME"], cfg.get("MAIL_PASSWORD", ""))
            server.send_message(msg)
        app.logger.info("Sent email to %s", msg["To"])
    except Exception:  # never crash a request because mail failed
        app.logger.exception("Could not send email to %s", msg["To"])


def send_email(to, subject, text, html=None):
    """Send in a background thread so the request returns instantly
    (and response time doesn't reveal whether an account exists)."""

    app = current_app._get_current_object()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = app.config.get("MAIL_SENDER") or app.config.get("MAIL_USERNAME") or "no-reply@localhost"
    msg["To"] = to
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")

    if not mail_configured(app):
        app.logger.warning("Email not configured — email to %s not sent:\n%s", to, text)
        return

    if app.config.get("BREVO_API_KEY"):
        threading.Thread(
            target=_send_brevo, args=(app, to, subject, text, html), daemon=True
        ).start()
        return

    threading.Thread(target=_send, args=(app, msg), daemon=True).start()
