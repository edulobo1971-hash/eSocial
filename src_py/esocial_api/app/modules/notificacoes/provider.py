import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.core.config import settings


class EmailProvider(Protocol):
    def send(self, from_email: str, to_email: str, subject: str, body: str) -> str:
        """Envia email e retorna provider_message_id."""


class StubEmailProvider:
    def send(self, from_email: str, to_email: str, subject: str, body: str) -> str:
        # Placeholder para troca por SMTP/API transacional.
        return "stub-message-id"


class SmtpEmailProvider:
    def send(self, from_email: str, to_email: str, subject: str, body: str) -> str:
        message = EmailMessage()
        message["From"] = from_email
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(body)

        if settings.smtp_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20) as client:
                if settings.smtp_username:
                    client.login(settings.smtp_username, settings.smtp_password)
                client.send_message(message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as client:
                if settings.smtp_tls:
                    client.starttls()
                if settings.smtp_username:
                    client.login(settings.smtp_username, settings.smtp_password)
                client.send_message(message)

        # SMTP padrao nao retorna id de mensagem consistente.
        return "smtp-sent"


def build_provider() -> EmailProvider:
    if settings.email_provider.lower() == "smtp":
        return SmtpEmailProvider()
    return StubEmailProvider()
