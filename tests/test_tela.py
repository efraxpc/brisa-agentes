"""CAPA 1 da tela local, com o agente simulado. Pula onde o Streamlit não está instalado (Cloud Build)."""
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from agente.agent import criar_agente  # noqa: E402
from agente.esquema import AVISO, Direito  # noqa: E402
from gcp import perguntar as nuvem  # noqa: E402

BASE = {"status": "ok", "tema": "assistencia", "resposta": "Ainda não.", "direitos": [], "artigos": ["27"], "falta_saber": "", "aviso": AVISO,
        "passos": ["entender", "rotear_pedido"], "segundos": 1.0, "tokens_entrada": 10, "tokens_saida": 5}


def abrir(monkeypatch, resposta):
    def consultar(url, token, pergunta, usuario):
        assert usuario == "teste"
        if isinstance(resposta, Exception):
            raise resposta
        return resposta
    monkeypatch.setattr(nuvem, "conectar", lambda: ("url", "token"))
    monkeypatch.setattr(nuvem, "consultar", consultar)
    app = AppTest.from_file("../tela/app.py", default_timeout=30).run()
    assert not app.exception and not any("None" in m.value for m in app.markdown)
    return app.chat_input[0].set_value("Meu voo atrasou").run()


def test_mostra_a_resposta_e_a_regra_que_mudou(monkeypatch):
    app = abrir(monkeypatch, BASE)
    assert not app.exception and any("Ainda não." in m.value for m in app.markdown)
    assert any("mudou em 2026" in e.label for e in app.expander)


@pytest.mark.parametrize("status", ["recusado", "sem_regra", "precisa_revisao"])
def test_outros_finais(monkeypatch, status):
    app = abrir(monkeypatch, {**BASE, "status": status, "tema": "", "artigos": []})
    assert not app.exception and len(app.warning) == 1


def test_erro_da_nuvem_nao_quebra_a_tela(monkeypatch):
    app = abrir(monkeypatch, nuvem.ErroAgente("HTTP 403"))
    assert not app.exception and "403" in app.error[0].value


def test_tela_conhece_todos_os_nos_e_direitos():
    from pathlib import Path
    fonte = (Path(__file__).parent.parent / "tela/app.py").read_text(encoding="utf-8")
    nos = {n.name for n in criar_agente().graph.nodes} - {"__START__"}
    assert all(f'"{x}"' in fonte for x in nos | set(Direito.__args__))


def test_pagina_do_experimento(monkeypatch):
    app = abrir(monkeypatch, BASE)
    app.button[1].click().run()
    assert not app.exception and "Experimento" in app.title[0].value
