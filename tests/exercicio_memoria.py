"""Provas do exercício. Não roda com a suíte: uv run pytest -q tests/exercicio_memoria.py"""
from agente.banco import buscar_regra
from agente.memoria import buscar_memorias, filtrar_por_data

DESDE = "2026-06-01"


def m(data):
    return {"tema": "assistencia", "texto": "t", **({"data": data} if data else {})}


def test_vencida_sai():
    assert filtrar_por_data([m("2026-05-31")], DESDE) == []


def test_do_mesmo_dia_ou_depois_fica():
    boas = [m("2026-06-01"), m("2026-07-10")]
    assert filtrar_por_data(boas, DESDE) == boas


def test_sem_data_nao_e_confiavel():
    assert filtrar_por_data([m(None)], DESDE) == []


def test_nao_altera_a_lista_original():
    lista = [m("2025-01-01"), m("2026-07-10")]
    filtrar_por_data(lista, DESDE)
    assert len(lista) == 2


def test_memorias_do_experimento_estao_vencidas():
    assert filtrar_por_data(buscar_memorias("assistencia"), buscar_regra("assistencia")["vigente_desde"]) == []
