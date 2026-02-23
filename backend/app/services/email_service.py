"""
Email service — sends outreach emails via SMTP (dev) or SendGrid (production).
"""

import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings


class EmailService:
    """Unified email sending interface."""

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> bool:
        """Send an email. Uses SMTP for dev, SendGrid if API key is configured."""
        if settings.SENDGRID_API_KEY and not settings.DEBUG:
            return await self._send_via_sendgrid(to_email, subject, body, html_body)
        return await self._send_via_smtp(to_email, subject, body, html_body)

    async def _send_via_smtp(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> bool:
        """Send via SMTP (works with Mailhog in development)."""
        msg = MIMEMultipart("alternative")
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = to_email
        msg["Subject"] = subject

        msg.attach(MIMEText(body, "plain"))
        if html_body:
            msg.attach(MIMEText(html_body, "html"))

        try:
            await aiosmtplib.send(
                msg,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USERNAME or None,
                password=settings.SMTP_PASSWORD or None,
                use_tls=settings.SMTP_USE_TLS,
            )
            return True
        except Exception as e:
            print(f"SMTP send failed: {e}")
            return False

    async def _send_via_sendgrid(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> bool:
        """Send via SendGrid API."""
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail, Content

            message = Mail(
                from_email=settings.SMTP_FROM_EMAIL,
                to_emails=to_email,
                subject=subject,
            )
            message.add_content(Content("text/plain", body))
            if html_body:
                message.add_content(Content("text/html", html_body))

            sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
            response = sg.send(message)
            return response.status_code in (200, 201, 202)
        except Exception as e:
            print(f"SendGrid send failed: {e}")
            return False
