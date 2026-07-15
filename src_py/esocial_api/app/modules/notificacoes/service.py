from datetime import datetime, timedelta

from app.modules.notificacoes.models import OutboxEmail
from app.modules.notificacoes.provider import EmailProvider


class EmailDispatchService:
    def __init__(self, provider: EmailProvider, max_attempts: int = 4) -> None:
        self.provider = provider
        self.max_attempts = max_attempts

    def render_template(self, template_name: str, context: dict) -> str:
        # Render simplificado para fase inicial.
        if template_name == "token_ativacao":
            return (
                "Seu token de ativacao foi gerado. "
                f"Use o codigo: {context.get('token_masked', '***')}."
            )
        if template_name == "convite_usuario":
            return (
                "Voce recebeu um convite de acesso ao sistema. "
                f"Token: {context.get('token_masked', '***')}. "
                f"Validade: {context.get('expires_at', '')}."
            )
        if template_name == "primeiro_acesso_aprovacao":
            return (
                "Novo pedido de primeiro acesso recebido. "
                f"Request ID: {context.get('request_id')}. "
                f"Empresa: {context.get('company_name')} | CNPJ: {context.get('cnpj')}. "
                f"Responsavel: {context.get('responsible_name')} | CPF: {context.get('cpf')}. "
                f"Email corporativo: {context.get('corporate_email')}."
            )
        if template_name == "token_redefinicao_senha":
            return (
                "Foi solicitada uma redefinicao de senha para sua conta. "
                f"Use o token: {context.get('token_masked', '***')}. "
                f"Validade: {context.get('expires_at', '')}."
            )
        return "Mensagem automatizada do sistema."

    def send_once(self, email: OutboxEmail, context: dict) -> tuple[str, str]:
        body = self.render_template(email.template_name, context)
        message_id = self.provider.send(
            from_email=email.from_email,
            to_email=email.to_email,
            subject=email.subject,
            body=body,
        )
        return "SENT", message_id

    def schedule_next_retry(self, attempts: int) -> datetime:
        # Backoff progressivo alinhado com o documento tecnico.
        if attempts <= 1:
            return datetime.utcnow() + timedelta(seconds=30)
        if attempts == 2:
            return datetime.utcnow() + timedelta(minutes=2)
        return datetime.utcnow() + timedelta(minutes=10)
