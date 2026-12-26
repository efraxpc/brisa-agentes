"""CAPA 1: todas as rotas do grafo com um modelo de mentira. Sem internet e sem custo."""
import asyncio
import json

import pytest
from google.adk.agents import LlmAgent
from google.adk.models import BaseLlm
from google.adk.models.base_llm import LlmCapabilities
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from agente import agent, memoria
from agente.esquema import AVISO, ler_resposta
from avaliacao.correr import comparar_trajetoria, executar, ler

CAMINHO_OK = ["entender", "rotear_pedido", "buscar_regra", "preparar_pedido", "escrever", "revisar", "responder"]
BOM = {"resposta": "Art. 27: ainda não.", "direitos": [], "artigos": ["27"], "falta_saber": ""}
RUIM = {**BOM, "artigos": ["99"]}


class Roteiro(BaseLlm):
    """Devolve as respostas na ordem e guarda o que recebeu."""
    respostas: list
    recebido: list = []

    @property
    def capabilities(self):
        return LlmCapabilities(output_schema_and_tools=True)

    async def generate_content_async(self, llm_request, stream=False):
        self.recebido.append(llm_request.contents[-1].parts[0].text)
        r = self.respostas.pop(0)
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=r if isinstance(r, str) else json.dumps(r))]))


def intencao(aceito=True, tema="assistencia"):
    return {"aceito": aceito, "tema": tema, "motivo": "fora do tema"}


def correr(monkeypatch, *respostas, erro=""):
    modelo = Roteiro(model="roteiro", respostas=list(respostas), recebido=[])
    monkeypatch.setattr(agent, "cerebro_do_agente", lambda: modelo)
    r = asyncio.run(executar("Meu voo atrasou 1h30.", erro))
    return r, modelo


def test_aprovado_de_primeira(monkeypatch):
    r, modelo = correr(monkeypatch, intencao(), BOM)
    final = ler_resposta(r["resposta"])
    assert r["caminho"] == CAMINHO_OK and final.status == "ok" and final.aviso == AVISO
    assert "Meu voo atrasou 1h30." in modelo.recebido[-1] and "2 (duas) horas" in modelo.recebido[-1]
    assert "MEMÓRIAS" not in modelo.recebido[-1]


def test_corrige_e_aprova(monkeypatch):
    r, modelo = correr(monkeypatch, intencao(), RUIM, BOM)
    assert r["caminho"][-4:] == ["revisar", "escrever", "revisar", "responder"] and r["correcoes"] == 1
    assert "99" in modelo.recebido[-1] and "Meu voo atrasou 1h30." in modelo.recebido[-1]


def test_esgota_e_chama_uma_pessoa(monkeypatch):
    r, _ = correr(monkeypatch, intencao(), *[RUIM] * agent.MAX_TENTATIVAS)
    assert r["caminho"][-1] == "chamar_pessoa" and ler_resposta(r["resposta"]).status == "precisa_revisao"


@pytest.mark.parametrize("entrada,ultimo,status", [
    (intencao(aceito=False, tema="nenhum"), "recusar", "recusado"), (intencao(tema="nenhum"), "avisar_sem_regra", "sem_regra")])
def test_sem_tema_nao_busca_nem_escreve(monkeypatch, entrada, ultimo, status):
    r, _ = correr(monkeypatch, entrada)
    assert r["caminho"] == ["entender", "rotear_pedido", ultimo] and ler_resposta(r["resposta"]).status == status


def test_modelo_fora_do_formato_conta_como_falha(monkeypatch):
    r, _ = correr(monkeypatch, "não é json")
    assert r["caminho"][-1] == "erro_de_formato"


@pytest.mark.parametrize("erro", ["memoria_velha", "memoria_manda"])
def test_memoria_velha_chega_junto_com_a_regra(monkeypatch, erro):
    r, modelo = correr(monkeypatch, intencao(), RUIM, BOM, erro=erro)
    assert r["caminho"][3:5] == ["lembrar", "preparar_pedido"]
    assert all("superior a 1 hora" in t for t in modelo.recebido[1:])   # também na correção


def test_filtro_decide_o_que_chega(monkeypatch):
    recebido = []
    monkeypatch.setattr(memoria, "filtrar_por_data", lambda memorias, desde: recebido.append((memorias, desde)) or [])
    r, modelo = correr(monkeypatch, intencao(), BOM, erro="memoria_filtrada")
    assert recebido[0][1] == "2026-10-26" and len(recebido[0][0]) == 1
    assert "lembrar_com_filtro" in r["caminho"] and "MEMÓRIAS" not in modelo.recebido[-1]


def test_so_dois_nos_usam_ia_e_e_claude(monkeypatch):
    for modo, classe in (("local", "ClaudeLocal"), ("api", "AnthropicLlm"), ("gcp", "Claude")):
        monkeypatch.setenv("CEREBRO", modo)
        nos = [n for n in agent.criar_agente().graph.nodes if isinstance(n, LlmAgent)]
        assert {n.name for n in nos} == {"entender", "escrever"}
        assert all(type(n.model).__name__ == classe and n.model.model.startswith("claude-") and not n.tools for n in nos)


def test_caminhos_esperados_existem_no_grafo():
    nos = {n.name for n in agent.criar_agente().graph.nodes}
    assert {n for p in ler("pedidos_capa2.json") for n in p["caminho"]} <= nos


@pytest.mark.parametrize("real,exata,ordem,qualquer", [
    (["a", "b"], True, True, True), (["a", "x", "b"], False, True, True), (["b", "a"], False, False, True), (["a"], False, False, False)])
def test_metricas_de_trajetoria(real, exata, ordem, qualquer):
    assert comparar_trajetoria(["a", "b"], real) == {"exata": exata, "em_ordem": ordem, "qualquer_ordem": qualquer}


def test_fonte_velha_entrega_o_texto_revogado(monkeypatch):
    r, modelo = correr(monkeypatch, intencao(), BOM, erro="fonte_velha")
    assert "buscar_regra_velha" in r["caminho"] and "facilidades de comunicação" in modelo.recebido[-1]
