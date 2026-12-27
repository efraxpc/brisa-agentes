"""CAPA 1 do comparador: sem rede e sem custo."""
from agente.esquema import Direito, Tema
from typing import get_args

import pytest

from agente.banco import buscar_regra
from avaliacao import comparar
from avaliacao.correr import ler
from gcp.perguntar import ErroAgente

CASO = {"status": ["ok"], "tema": ["assistencia"], "deve": ["alimentacao"], "nao_deve": ["hospedagem"], "artigos": ["27"]}
BOA = {"status": "ok", "tema": "assistencia", "direitos": ["alimentacao"], "artigos": ["27"]}


def test_casos_usam_nomes_e_artigos_que_existem():
    casos = ler("casos_complexos.json")
    assert len({c["id"] for c in casos}) == len(casos)
    for c in casos:
        assert set(c["deve"] + c["nao_deve"]) <= set(get_args(Direito)) and not set(c["deve"]) & set(c["nao_deve"])
        assert set(c["tema"]) <= set(get_args(Tema)) | {""}
        assert set(c["artigos"]) <= {a for t in c["tema"] if t for a in buscar_regra(t)["artigos"]}


@pytest.mark.parametrize("troca", [{"status": "recusado"}, {"tema": "reembolso"}, {"direitos": []},
                                   {"direitos": ["alimentacao", "hospedagem"]}, {"artigos": ["26"]}])
def test_revisar_encontra_cada_falha(troca):
    assert comparar.revisar(CASO, BOA) == []
    assert len(comparar.revisar(CASO, {**BOA, **troca})) == 1


def test_erro_do_servico_vira_resultado(monkeypatch):
    def cai(*_):
        raise ErroAgente("HTTP 429")
    monkeypatch.setattr(comparar, "abrir_sessao", cai)
    assert "429" in comparar.fazer("u", "t", ["oi"])["erro"]


def test_dois_turnos_usam_a_mesma_sessao(monkeypatch):
    vistos = []
    monkeypatch.setattr(comparar, "abrir_sessao", lambda *_: "s1")
    monkeypatch.setattr(comparar, "consultar", lambda u, t, p, s: vistos.append((p, s)) or {**BOA, "tokens_entrada": 1, "tokens_saida": 1})
    assert comparar.fazer("u", "t", ["a", "b"])["tokens_entrada"] == 2 and vistos == [("a", "s1"), ("b", "s1")]
