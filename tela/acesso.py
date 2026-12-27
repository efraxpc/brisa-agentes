"""Quem está usando a tela e quanto ainda pode perguntar. Neste PC nada disto se aplica: só você a abre."""
import hashlib
import os
import threading
from datetime import datetime, timedelta, timezone

CHAVES_IAP = "https://www.gstatic.com/iap/verify/public_key"
BRASILIA = timezone(timedelta(hours=-3))


class SemAcesso(RuntimeError):
    """O IAP não confirmou quem é a pessoa."""


def pessoa(cabecalhos) -> str:
    """E-mail confirmado pela assinatura do IAP. O cabeçalho simples com o e-mail não serve: pode ser falsificado."""
    audiencia = os.getenv("IAP_AUDIENCIA")
    if not audiencia:
        return "local"
    from google.auth.exceptions import GoogleAuthError
    from google.auth.transport.requests import Request
    from google.oauth2 import id_token
    try:
        dados = id_token.verify_token(cabecalhos.get("X-Goog-Iap-Jwt-Assertion") or "", Request(), audience=audiencia, certs_url=CHAVES_IAP)
    except (ValueError, GoogleAuthError) as e:
        raise SemAcesso("Não consegui confirmar a sua conta. Recarregue a página.") from e
    if dados.get("iss") != "https://cloud.google.com/iap" or not dados.get("email"):
        raise SemAcesso("Não consegui confirmar a sua conta. Recarregue a página.")
    return dados["email"].lower()


def codigo(email: str) -> str:
    """O agente recebe um código, não o e-mail."""
    return "teste" if email == "local" else hashlib.sha256(email.encode()).hexdigest()[:16]


class Limite:
    """Perguntas por pessoa e por dia. Fica na memória: vale porque há no máximo uma instância, e zera se ela desligar."""

    def __init__(self, por_dia: int):
        self.por_dia, self.dia, self.usos, self.trava = por_dia, "", {}, threading.Lock()

    def usar(self, quem: str) -> bool:
        hoje = datetime.now(BRASILIA).date().isoformat()
        with self.trava:
            if hoje != self.dia:
                self.dia, self.usos = hoje, {}
            if self.por_dia and self.usos.get(quem, 0) >= self.por_dia:
                return False
            self.usos[quem] = self.usos.get(quem, 0) + 1
            return True
