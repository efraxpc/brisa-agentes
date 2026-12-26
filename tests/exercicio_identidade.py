"""Confere o exercício: uv run pytest -q tests/exercicio_identidade.py"""
import pytest

from estudo.regra_identidade import AGENTE, ANTHROPIC, GOOGLE, aceitar

AGORA = 1_000_000
CERTO = {"iss": GOOGLE, "aud": ANTHROPIC, "sub": AGENTE, "exp": AGORA + 3600}


def test_aceita_o_agente():
    assert aceitar(CERTO, AGORA) is True


@pytest.mark.parametrize("campo,valor", [
    pytest.param("iss", "https://site-falso.com", id="outro_assinou"),
    pytest.param("aud", "https://outro-servico.com", id="feito_para_outro_servico"),
    pytest.param("sub", "102073002893171128297", id="conta_do_cloud_build"),
    pytest.param("exp", AGORA - 1, id="vencido"),
    pytest.param("exp", AGORA, id="vence_agora"),
])
def test_recusa(campo, valor):
    assert aceitar({**CERTO, campo: valor}, AGORA) is False
