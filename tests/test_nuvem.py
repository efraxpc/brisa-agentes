"""CAPA 1 do que muda na nuvem: Claude pela API e memória no Firestore. Sem rede e sem custo."""
import asyncio
import json

import pytest

from agente import agent, banco, cerebro, memoria
from avaliacao.correr import executar
from gcp.semear_memorias import documentos
from tests.test_grafo import BOM, CAMINHO_OK, intencao


class ClienteFalso:
    """Responde como a API da Anthropic e guarda o que recebeu."""

    def __init__(self, respostas):
        self.respostas, self.pedidos, self.messages = list(respostas), [], self

    async def create(self, **pedido):
        from anthropic.types import Message
        self.pedidos.append(pedido)
        texto = self.respostas.pop(0)
        ferramentas = pedido.get("tools") or []
        bloco = ({"type": "tool_use", "id": "t1", "name": ferramentas[0]["name"], "input": texto if isinstance(texto, dict) else json.loads(texto)}
                 if ferramentas else {"type": "text", "text": texto})
        return Message.model_validate({"id": "m", "type": "message", "role": "assistant", "model": "x", "content": [bloco],
                                       "stop_reason": "tool_use" if ferramentas else "end_turn", "stop_sequence": None,
                                       "usage": {"input_tokens": 10, "output_tokens": 5}})


def test_grafo_inteiro_com_o_conector_da_api(monkeypatch):
    from google.adk.models.anthropic_llm import AnthropicLlm
    monkeypatch.setenv("CEREBRO", "api")
    assert type(cerebro.cerebro_do_agente()) is AnthropicLlm
    falso = ClienteFalso([intencao(), BOM])
    monkeypatch.setattr(AnthropicLlm, "_anthropic_client", falso)
    r = asyncio.run(executar("Meu voo atrasou 1h30.", ""))
    assert r["caminho"] == CAMINHO_OK and len(falso.pedidos) == 2
    assert {p["model"] for p in falso.pedidos} == {cerebro.MODELO_AGENTE}


def test_juiz_pela_api(monkeypatch):
    import anthropic
    monkeypatch.setenv("CEREBRO", "api")
    monkeypatch.setattr(anthropic, "AsyncAnthropic", lambda: ClienteFalso(["nota"]))
    assert asyncio.run(cerebro.perguntar_ao_juiz("s", "p")) == ("nota", 10, 5)


def test_sem_chave_nao_vira_reprovacao(monkeypatch):
    import anthropic
    monkeypatch.setenv("CEREBRO", "api")

    def sem_chave():
        raise anthropic.AnthropicError("sem chave")
    monkeypatch.setattr(anthropic, "AsyncAnthropic", sem_chave)
    with pytest.raises(cerebro.ErroCerebro):
        asyncio.run(cerebro.perguntar_ao_juiz("s", "p"))


def test_firestore_devolve_o_mesmo_que_o_arquivo(monkeypatch):
    class Doc:
        def __init__(self, dados):
            self.dados = dados

        def to_dict(self):
            return self.dados

    class Firestore:
        def collection(self, nome):
            assert nome == "memorias"
            return self

        def stream(self):
            return [Doc(d) for d in documentos().values()]

    antes = memoria.buscar_memorias("assistencia")
    monkeypatch.setattr(banco, "cliente", Firestore)
    monkeypatch.setenv("MEMORIA", "firestore")
    assert antes and memoria.buscar_memorias("assistencia") == antes


@pytest.fixture
def regra(monkeypatch):
    for nome in ("FEDERATION_RULE_ID", "ORGANIZATION_ID", "SERVICE_ACCOUNT_ID", "WORKSPACE_ID"):
        monkeypatch.setenv(f"ANTHROPIC_{nome}", nome.lower())
    monkeypatch.setenv("CEREBRO", "api")


def test_com_regra_nao_usa_chave(monkeypatch, regra):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "nao-deve-ser-usada")
    cliente = cerebro.cerebro_do_agente().client
    assert cliente.credentials is not None and cliente.api_key is None


@pytest.mark.parametrize("conta,esperadas", [("", ["identity"]), ("build@x", ["token", "build@x:generateIdToken"])])
def test_identidade_no_cloud_run_e_no_cloud_build(monkeypatch, conta, esperadas):
    from agente import identidade
    chamadas = []

    def abrir(url, cabecalhos, dados=None):
        chamadas.append(url.split("?")[0].split("/")[-1])
        return "jwt" if "/identity" in url else json.dumps({"access_token": "a", "token": "jwt"})

    monkeypatch.setattr(identidade, "_abrir", abrir)
    monkeypatch.setenv("IDENTIDADE_CONTA", conta)
    assert identidade.token_do_google() == "jwt" and chamadas == esperadas
