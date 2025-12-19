import logging
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from aiosmtplib import SMTP

logger = logging.getLogger(__name__)


async def send_email(
    smtp_host: str,
    smtp_port: int,
    smtp_login: str,
    smtp_password: str,
    from_email: str,
    to_email: str,
    subject: str,
    body: str
) -> bool:
    """
    Send email via SMTP
    Returns True if successful, False otherwise
    """
    try:
        # Create message
        message = MIMEMultipart()
        message["From"] = from_email
        message["To"] = to_email
        message["Subject"] = subject

        # Add body
        message.attach(MIMEText(body, "plain", "utf-8"))

        # Create SSL context without certificate verification
        tls_context = ssl.create_default_context()
        tls_context.check_hostname = False
        tls_context.verify_mode = ssl.CERT_NONE

        # Send email
        smtp = SMTP(hostname=smtp_host, port=smtp_port, start_tls=True, tls_context=tls_context)
        await smtp.connect()
        await smtp.login(smtp_login, smtp_password)
        await smtp.send_message(message)
        await smtp.quit()

        logger.info(f"Email sent successfully to {to_email}")
        return True

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def format_message_email(
    chat_title: str,
    sender_username: str,
    message_text: str,
    trigger_keyword: str = None,
    is_manual: bool = False
) -> tuple[str, str]:
    """
    Format email subject and body
    Returns (subject, body)
    """
    if is_manual:
        subject = f"[Manual] Message from {chat_title}"
    else:
        subject = f"[Trigger: {trigger_keyword}] Message from {chat_title}"

    body = f"""
Chat: {chat_title}
Sender: @{sender_username if sender_username else 'Unknown'}
{'Manual trigger by admin' if is_manual else f'Triggered by keyword: {trigger_keyword}'}

Message:
{message_text}

---
This email was sent automatically by Telegram Chat Monitor Bot
"""

    return subject, body
