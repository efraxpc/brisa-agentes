"""Executa o agente e guarda o que ele fez: caminho pelos nós, resposta e tokens."""
import asyncio
import json
from pathlib import Path
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402
from agente.agent import criar_agente  # noqa: E402

RESULTADOS = RAIZ / "resultados"
VAGAS = asyncio.Semaphore(4)


async def executar(pedido: str, erro: str = "") -> dict:
    async with VAGAS:
        runner = InMemoryRunner(node=criar_agente(erro), app_name="passageiro")
        sessao = await runner.session_service.create_session(app_name="passageiro", user_id="eval")
        caminho, texto, entrada, saida = [], "", 0, 0
        msg = types.Content(role="user", parts=[types.Part(text=pedido)])
        try:
            async for ev in runner.run_async(user_id="eval", session_id=sessao.id, new_message=msg):
                if ev.usage_metadata:
                    entrada += ev.usage_metadata.prompt_token_count or 0
                    saida += ev.usage_metadata.candidates_token_count or 0
                if ev.output is not None and ev.node_info:
                    no = ev.node_info.path.split("/")[-1].split("@")[0]   # grafo@1/revisar@2 -> revisar
                    caminho.append(no)
                    texto = ev.output if isinstance(ev.output, str) else ""
        except ValueError as e:   # o modelo devolveu algo fora do esquema: é falha do agente, não da avaliação
            caminho.append("erro_de_formato")
            texto = str(e)[:200]
        return {"pedido": pedido, "caminho": caminho, "correcoes": max(0, caminho.count("escrever") - 1),
                "resposta": texto, "tokens_entrada": entrada, "tokens_saida": saida}


def comparar_trajetoria(esperada: list, real: list) -> dict:
    """Três métricas de trajetória, aplicadas ao caminho pelos nós."""
    it = iter(real)
    return {"exata": real == esperada,
            "em_ordem": all(n in it for n in esperada),
            "qualquer_ordem": all(real.count(n) >= esperada.count(n) for n in set(esperada))}


def guardar(nome: str, dados) -> Path:
    RESULTADOS.mkdir(exist_ok=True)
    arq = RESULTADOS / nome
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    return arq


def ler(nome: str):
    return json.loads((RAIZ / "dados" / nome).read_text(encoding="utf-8"))
