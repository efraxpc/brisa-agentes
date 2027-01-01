"""CAPA 1 da conversa (spec 003): o agente usa a ficha, atualiza e diz o que lembrou. Modelo de mentira, sem custo."""
import asyncio

from google.adk.runners import InMemoryRunner
from google.genai import types

from agente import agent
from agente.esquema import ler_resposta
from test_grafo import BOM, RUIM, Roteiro, intencao

LEMBREI = "Considerei o que você contou antes: "


class Ouvinte(Roteiro):
    """Guarda também a instrução que cada nó recebeu."""
    instrucoes: list = []

    async def generate_content_async(self, llm_request, stream=False):
        self.instrucoes.append(str(llm_request.config.system_instruction))
        async for r in super().generate_content_async(llm_request, stream):
            yield r


def conversar(monkeypatch, *turnos, caso=None):
    """Cada turno: (pergunta, respostas do modelo). Devolve as respostas finais e o modelo."""
    modelo = Ouvinte(model="roteiro", respostas=[r for _, rs in turnos for r in rs], recebido=[], instrucoes=[])
    monkeypatch.setattr(agent, "cerebro_do_agente", lambda: modelo)

    async def rodar():
        runner, finais = InMemoryRunner(node=agent.criar_agente(), app_name="p"), []
        s = await runner.session_service.create_session(app_name="p", user_id="u", state={"caso": caso} if caso is not None else {})
        for pergunta, _ in turnos:
            async for ev in runner.run_async(user_id="u", session_id=s.id, new_message=types.Content(role="user", parts=[types.Part(text=pergunta)])):
                if isinstance(ev.output, str) and ev.output.startswith("{"):
                    texto = ev.output
            finais.append(ler_resposta(texto))
        return finais
    return asyncio.run(rodar()), modelo


def test_usa_o_que_foi_dito_antes_e_avisa(monkeypatch):
    (um, dois), modelo = conversar(monkeypatch,
        ("Meu voo atrasou 3 horas.", [{**intencao(), "o_que_houve": "atraso", "horas_espera": 3}, BOM]), ("Me devem comida?", [intencao(), BOM]))
    assert LEMBREI not in um.resposta and "3 horas de espera" not in modelo.instrucoes[0]
    assert "3 horas de espera" in modelo.instrucoes[2]            # entender conhece a ficha
    assert "FATOS DITOS ANTES: voo atrasado, 3 horas de espera" in modelo.recebido[3]   # escrever também
    assert dois.resposta.endswith(LEMBREI + "voo atrasado, 3 horas de espera.")
    assert dois.caso == {"tema": "assistencia", "o_que_houve": "atraso", "horas_espera": 3, "mora_na_cidade": None}


def test_vale_o_dado_novo(monkeypatch):
    antes = {"tema": "assistencia", "o_que_houve": "atraso", "horas_espera": 5}
    (r,), modelo = conversar(monkeypatch, ("Me enganei, é 1 hora e meia.", [{**intencao(), "horas_espera": 1.5}, BOM]), caso=antes)
    assert r.caso["horas_espera"] == 1.5 and "5 horas" not in modelo.recebido[-1].replace("1,5 horas", "")
    assert r.resposta.endswith(LEMBREI + "voo atrasado.")         # o que acabou de dizer não é lembrança


def test_a_ficha_continua_na_correcao(monkeypatch):
    _, modelo = conversar(monkeypatch, ("Me devem comida?", [intencao(), RUIM, BOM]), caso={"horas_espera": 3})
    assert all("3 horas de espera" in t for t in modelo.recebido[1:])


def test_outro_assunto_nao_usa_nem_perde_a_ficha(monkeypatch):
    antes = {"tema": "assistencia", "o_que_houve": "atraso", "horas_espera": 3, "mora_na_cidade": None}
    (mala, fora), modelo = conversar(monkeypatch, ("Quantos quilos na mala?", [intencao(tema="bagagem_mao"), {**BOM, "artigos": ["14"]}]),
                                     ("Qual a capital da França?", [intencao(aceito=False, tema="nenhum")]), caso=antes)
    assert LEMBREI not in mala.resposta and "FATOS" not in modelo.recebido[1]
    assert mala.caso == fora.caso == {**antes, "tema": "bagagem_mao"}


def test_ficha_com_dados_da_pessoa_nao_chega_ao_modelo(monkeypatch):
    (r,), modelo = conversar(monkeypatch, ("Me devem comida?", [intencao(), BOM]), caso={"nome": "Maria Souza", "o_que_houve": "Maria Souza", "horas_espera": 3})
    assert "Maria" not in str(modelo.instrucoes) + str(modelo.recebido) + r.model_dump_json()


def test_sem_ficha_tudo_continua_igual(monkeypatch):
    """Critério 10: uma pergunta solta gera o mesmo pedido de antes."""
    (r,), modelo = conversar(monkeypatch, ("Meu voo atrasou 1h30.", [intencao(), BOM]))
    assert "DITO ANTES" not in modelo.instrucoes[0] and "FATOS" not in modelo.recebido[1] and r.resposta == BOM["resposta"]
