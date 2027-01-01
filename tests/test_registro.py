"""CAPA 1 do registro por pedido (spec 005): um por pedido, só com campos da lista e sem texto da pessoa."""
import asyncio
import json

import pytest
from google.adk.runners import InMemoryRunner
from google.genai import types

from agente import agent, registro
from agente.esquema import ler_resposta
from test_grafo import BOM, RUIM, Roteiro, correr, intencao

CAMPOS = {"severity", "message", "evento", "status", "tema", "tentativas", "segundos", "origem", "versao"}
RASTRO = "logging.googleapis.com/trace"


@pytest.fixture(autouse=True)
def no_cloud_run(monkeypatch):
    monkeypatch.setenv("K_SERVICE", "passageiro-agente")
    monkeypatch.setenv("K_REVISION", "passageiro-agente-00007")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "projeto-ficticio")


def linhas(capsys):
    return [json.loads(t) for t in capsys.readouterr().out.splitlines() if t.startswith("{")]


@pytest.mark.parametrize("respostas,status,tema,tentativas", [
    ([intencao(), BOM], "ok", "assistencia", 1),
    ([intencao(), RUIM, BOM], "ok", "assistencia", 2),
    ([intencao(), RUIM, RUIM], "precisa_revisao", "assistencia", 2),
    ([intencao(tema="nenhum")], "sem_regra", "nenhum", 0),
    ([intencao(aceito=False, tema="nenhum")], "recusado", "nenhum", 0)])
def test_um_registro_em_cada_final(monkeypatch, capsys, respostas, status, tema, tentativas):
    correr(monkeypatch, *respostas)
    r, = linhas(capsys)
    assert (r["status"], r["tema"], r["tentativas"]) == (status, tema, tentativas)
    assert r["evento"] == "pedido_concluido" and r["versao"] == "passageiro-agente-00007" and 0 <= r["segundos"] < 60


@pytest.mark.parametrize("respostas", [[intencao(), BOM], [intencao(), RUIM, RUIM], [intencao(aceito=False, tema="nenhum")]])
def test_sem_texto_nem_codigo_da_pessoa(monkeypatch, capsys, respostas):
    correr(monkeypatch, *respostas)
    r, = linhas(capsys)
    assert set(r) - {RASTRO} == CAMPOS
    tudo = json.dumps(r, ensure_ascii=False)
    # pergunta, resposta, motivo da recusa e código da pessoa
    assert [t for t in ("Meu voo", "1h30", "Art. 27", "fora do tema", "eval") if t in tudo] == []


def conversa(monkeypatch, usuario, *respostas, perguntas):
    modelo = Roteiro(model="roteiro", respostas=list(respostas), recebido=[])
    monkeypatch.setattr(agent, "cerebro_do_agente", lambda: modelo)

    async def rodar():
        runner = InMemoryRunner(node=agent.criar_agente(), app_name="p")
        s = await runner.session_service.create_session(app_name="p", user_id=usuario)
        for t in perguntas:
            async for _ in runner.run_async(user_id=usuario, session_id=s.id, new_message=types.Content(role="user", parts=[types.Part(text=t)])):
                pass
    asyncio.run(rodar())


def test_a_segunda_pergunta_nao_herda_da_primeira(monkeypatch, capsys):
    conversa(monkeypatch, "a1b2", intencao(), RUIM, BOM, intencao(tema="nenhum"), intencao(aceito=False, tema="nenhum"), perguntas=["um", "dois", "tres"])
    assert [(r["status"], r["tema"], r["tentativas"]) for r in linhas(capsys)] == [
        ("ok", "assistencia", 2), ("sem_regra", "nenhum", 0), ("recusado", "nenhum", 0)]


@pytest.mark.parametrize("usuario,origem", [("teste", "teste"), ("a1b2c3", "pessoa")])
def test_separa_as_nossas_provas(monkeypatch, capsys, usuario, origem):
    conversa(monkeypatch, usuario, intencao(tema="nenhum"), perguntas=["oi"])
    assert [r["origem"] for r in linhas(capsys)] == [origem]


def test_se_o_registro_falha_a_resposta_chega(monkeypatch, capsys):
    def quebra(*_):
        raise RuntimeError("Meu voo atrasou")
    monkeypatch.setattr(registro, "montar", quebra)
    r, _ = correr(monkeypatch, intencao(), BOM)
    assert ler_resposta(r["resposta"]).status == "ok"
    aviso, = linhas(capsys)
    assert aviso["evento"] == "registro_falhou" and "Meu voo" not in json.dumps(aviso)


def test_neste_pc_nao_registra(monkeypatch, capsys):
    monkeypatch.delenv("K_SERVICE")
    correr(monkeypatch, intencao(), BOM)
    assert linhas(capsys) == []
