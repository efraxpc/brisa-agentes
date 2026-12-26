"""CAPA 1: os dados combinam entre si e as revisões por código pegam o que devem pegar."""
import json
from typing import get_args

import pytest

from agente.agent import problemas
from agente.esquema import Tema
from avaliacao import piramide
from avaliacao.correr import ler
from avaliacao.piramide import revisar_codigo

G01 = next(g for g in ler("golden_set.json") if g["id"] == "G01")


def resposta(**muda):
    return json.dumps({"status": "ok", "tema": "assistencia", "resposta": "x", "direitos": [], "artigos": ["27"], **muda})


def test_temas_iguais_em_todos_os_arquivos():
    temas = {r["tema"] for r in ler("regras.json")}
    assert temas | {"nenhum"} == set(get_args(Tema))
    assert {g["tema"] for g in ler("golden_set.json")} <= temas
    assert {p["tema"] for p in ler("pedidos_capa2.json")} == temas | {""}


def test_memorias_do_experimento_estao_vencidas():
    desde = {r["tema"]: r["vigente_desde"] for r in ler("regras.json")}
    assert {m["tema"] for m in ler("memorias.json")} == {"assistencia", "informacao"}
    assert all(m["data"] < desde[m["tema"]] for m in ler("memorias.json"))


def test_regra_vigente_nao_traz_o_texto_revogado():
    textos = {r["tema"]: r["texto"] for r in ler("regras.json")}
    assert "1 (uma) hora" not in textos["assistencia"] and "30 (trinta) minutos" not in textos["informacao"]


def test_resposta_boa_passa():
    assert revisar_codigo(resposta(), G01) == []


@pytest.mark.parametrize("ruim,trecho", [
    ("não é json", "JSON"), (resposta(direitos=["internet_telefone"]), "direitos"), (resposta(artigos=["99"]), "artigo"),
    (resposta(tema="reembolso"), "tema"), (resposta(status="precisa_revisao"), "status")])
def test_revisao_por_codigo_pega_o_erro(ruim, trecho):
    assert trecho in " ".join(revisar_codigo(ruim, G01))


def test_agente_se_revisa_sem_o_gabarito():
    ok = {"resposta": "x", "artigos": ["27"], "direitos": ["internet_telefone"]}
    assert problemas(ok, ["26", "27"]) == []   # direito errado é trabalho da avaliação, não do agente
    assert len(problemas({**ok, "resposta": " ", "artigos": []}, ["27"])) == 2


def test_revisao_humana_a_cegas(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(piramide, "RESULTADOS", tmp_path)
    for nome, nota in (("capa3_normal", 5), ("capa3_fonte_velha", 2)):
        (tmp_path / f"{nome}.json").write_text(json.dumps([{"id": "G01", "resposta": resposta(), "juiz": {"nota": nota}}]), encoding="utf-8")
    assert piramide.capa4()
    planilha = tmp_path / "revisao_humana.csv"
    linhas = planilha.read_text(encoding="utf-8-sig").splitlines()
    assert len(linhas) == 3 and not any("capa3" in x or "fonte" in x for x in linhas)
    planilha.write_text("\n".join([linhas[0]] + [x + "5" for x in linhas[1:]]), encoding="utf-8-sig")
    assert piramide.capa4() and "1/2" in capsys.readouterr().out
