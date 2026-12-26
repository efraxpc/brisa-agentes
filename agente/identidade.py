"""Conecta à API da Anthropic sem chave: o Google confirma quem somos e recebemos um acesso curto.

Cloud Run entrega a identidade pelo servidor de metadados. Cloud Build não: lá a conta pede a própria
identidade à API de credenciais (IDENTIDADE_CONTA diz qual conta é).
"""
import json
import os
import urllib.request

METADADOS = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default"
PUBLICO = "https://api.anthropic.com"


def _abrir(url: str, cabecalhos: dict, dados: dict | None = None) -> str:
    corpo = json.dumps(dados).encode() if dados is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=corpo, headers=cabecalhos), timeout=20) as r:
        return r.read().decode()


def token_do_google() -> str:
    google = {"Metadata-Flavor": "Google"}
    conta = os.getenv("IDENTIDADE_CONTA")
    if not conta:
        return _abrir(f"{METADADOS}/identity?audience={PUBLICO}&format=full", google)
    acesso = json.loads(_abrir(f"{METADADOS}/token", google))["access_token"]
    url = f"https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{conta}:generateIdToken"
    resposta = _abrir(url, {"Authorization": f"Bearer {acesso}", "Content-Type": "application/json"},
                      {"audience": PUBLICO, "includeEmail": True})
    return json.loads(resposta)["token"]


def cliente_anthropic():
    """Com regra de federação usa a identidade do Google; sem ela, ANTHROPIC_API_KEY."""
    from anthropic import AsyncAnthropic
    regra = os.getenv("ANTHROPIC_FEDERATION_RULE_ID")
    if not regra:
        return AsyncAnthropic()
    from anthropic.lib.credentials import WorkloadIdentityCredentials
    return AsyncAnthropic(credentials=WorkloadIdentityCredentials(
        identity_token_provider=token_do_google, federation_rule_id=regra,
        organization_id=os.environ["ANTHROPIC_ORGANIZATION_ID"], service_account_id=os.environ["ANTHROPIC_SERVICE_ACCOUNT_ID"],
        workspace_id=os.environ["ANTHROPIC_WORKSPACE_ID"]))
