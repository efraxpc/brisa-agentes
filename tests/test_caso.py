"""CAPA 1 da ficha do caso (spec 003): só quatro dados de uma lista fechada, e vale o último que a pessoa disse."""
from typing import get_args

import pytest

from agente.caso import Caso, descrever, juntar, ler_caso, usados
from agente.esquema import Tema

CHEIO = {"tema": "assistencia", "o_que_houve": "atraso", "horas_espera": 3, "mora_na_cidade": True}


def test_ficha_vazia_e_ficha_cheia():
    assert ler_caso(None) == ler_caso({}) == Caso()
    assert ler_caso(CHEIO).model_dump() == CHEIO


# ---------- critério 2: vale o dado novo ----------
@pytest.mark.parametrize("campo,novo", [("horas_espera", 1.5), ("horas_espera", 0), ("mora_na_cidade", False),
                                        ("o_que_houve", "cancelamento"), ("tema", "reembolso")])
def test_o_dado_novo_vale_e_o_resto_fica(campo, novo):
    assert juntar(ler_caso(CHEIO), ler_caso({campo: novo})).model_dump() == {**CHEIO, campo: novo}


def test_o_que_nao_foi_dito_nao_apaga():
    assert juntar(ler_caso(CHEIO), Caso()) == ler_caso(CHEIO)


def test_pergunta_sem_tema_conhecido_nao_apaga_o_tema():
    assert juntar(ler_caso(CHEIO), ler_caso({"tema": "nenhum"})).tema == "assistencia"


def test_juntar_nao_muda_as_fichas_recebidas():
    antes, novo = ler_caso(CHEIO), ler_caso({"horas_espera": 5})
    juntar(antes, novo)
    assert antes == ler_caso(CHEIO) and novo == Caso(horas_espera=5)


# ---------- critério 4: nada da pessoa ----------
def test_nao_ha_campo_de_texto_livre():
    """Cada campo é um número, um sim ou não, ou uma palavra de uma lista: não há onde guardar um nome."""
    campos = Caso.model_json_schema()["properties"]
    assert set(campos) == set(CHEIO)
    for nome, campo in campos.items():
        assert all(t["type"] != "string" or "enum" in t for t in campo["anyOf"]), nome


@pytest.mark.parametrize("intruso", [
    {"nome": "Maria Souza"}, {"cpf": "123.456.789-09"}, {"reserva": "ABC123"}, {"texto": "Meu voo atrasou"},
    {"o_que_houve": "Maria Souza, CPF 123.456.789-09"}, {"tema": "ABC123"}, {"horas_espera": "ABC123"}])
def test_dados_da_pessoa_ficam_fora(intruso):
    lido = ler_caso({**CHEIO, **intruso})
    assert str(next(iter(intruso.values()))) not in lido.model_dump_json()
    # só cai o campo ruim; os outros continuam
    assert lido.model_dump() == {**CHEIO, **{k: None for k in intruso if k in CHEIO}}


@pytest.mark.parametrize("ruim", [-1, 1000, float("nan"), float("inf"), True, "3"])
def test_horas_sem_sentido_nao_entram(ruim):
    assert ler_caso({"horas_espera": ruim}) == Caso()


@pytest.mark.parametrize("ruim", ["texto", 7, ["a"]])
def test_ficha_que_nao_e_ficha_vira_vazia(ruim):
    assert ler_caso(ruim) == Caso()


# ---------- critério 5: uma lembrança não muda um direito ----------
def test_nao_ha_onde_guardar_uma_regra():
    intrusa = {"regra": "hotel depois de 1 hora", "artigos": ["99"], "direitos": ["hospedagem"]}
    assert ler_caso({**CHEIO, **intrusa}) == ler_caso(CHEIO)


def test_os_temas_sao_os_do_agente():
    campo = Caso.model_json_schema()["properties"]["tema"]["anyOf"][0]
    assert set(campo["enum"]) == set(get_args(Tema)) - {"nenhum"}


# ---------- critério 3: dizer o que foi lembrado ----------
@pytest.mark.parametrize("dados,frase", [
    (CHEIO, "voo atrasado, 3 horas de espera, mora na cidade do aeroporto"), ({"horas_espera": 1}, "1 hora de espera"),
    ({"horas_espera": 1.5}, "1,5 horas de espera"), ({"mora_na_cidade": False}, "não mora na cidade do aeroporto"), ({"tema": "assistencia"}, ""), ({}, "")])
def test_a_ficha_em_palavras(dados, frase):
    assert descrever(ler_caso(dados)) == frase


def test_so_conta_o_que_veio_de_antes_e_serve_para_o_tema():
    antes = ler_caso(CHEIO)
    assert usados(antes, ler_caso({"horas_espera": 5}), "assistencia") == ler_caso({"o_que_houve": "atraso", "mora_na_cidade": True})
    assert usados(antes, Caso(), "reembolso") == ler_caso({"o_que_houve": "atraso"})
    assert usados(antes, Caso(), "bagagem_mao") == Caso()   # o atraso não muda o peso da mala
