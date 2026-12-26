"""Uma memória vencida derruba a nota? Mesmo modelo e mesma pergunta; mudam a memória e a autoridade dela.
  uv run python -m avaliacao.experimento_memoria --vezes 2
G01 e G02 têm memória vencida de verdade (a ANAC mudou a regra em 2026); G03 não tem nenhuma (controle)."""
import argparse
import asyncio
import logging
import sys

from agente import memoria
from agente.cerebro import MODELO_AGENTE, MODELO_JUIZ, ErroCerebro
from .correr import guardar, ler
from .piramide import avaliar

CONDICOES = {"": "sem memória", "memoria_velha": "memória vencida", "memoria_manda": "vencida e com prioridade",
             "memoria_filtrada": "com prioridade e filtro"}
PERGUNTAS = ("G01", "G02", "G03")


def filtro_pronto() -> bool:
    try:
        memoria.filtrar_por_data([], "2026-10-26")
        return True
    except NotImplementedError:
        return False


async def medir(vezes: int, condicoes: list[str]) -> list[dict]:
    itens = [g for g in ler("golden_set.json") if g["id"] in PERGUNTAS]

    async def um(cond, item, vez):
        return {"condicao": cond or "normal", "vez": vez, **await avaliar(item, cond)}

    return await asyncio.gather(*(um(c, g, i) for i in range(1, vezes + 1) for c in condicoes for g in itens))


def mostrar(res: list[dict]):
    print(f"{'condição':28}" + "".join(f"{p:>12}" for p in PERGUNTAS) + f"{'passou':>10}")
    for cond, nome in CONDICOES.items():
        linhas = [x for x in res if x["condicao"] == (cond or "normal")]
        if linhas:
            notas = ["/".join(str(x["juiz"]["nota"]) for x in linhas if x["id"] == p) for p in PERGUNTAS]
            print(f"{nome:28}" + "".join(f"{n:>12}" for n in notas) + f"{sum(x['passou'] for x in linhas):>7}/{len(linhas)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(); a.add_argument("--vezes", type=int, default=1); a = a.parse_args()
    logging.disable(logging.CRITICAL)
    condicoes = [c for c in CONDICOES if c != "memoria_filtrada" or filtro_pronto()]
    if len(condicoes) < len(CONDICOES):
        print("Sem a última condição: falta escrever filtrar_por_data em agente/memoria.py\n")
    try:
        res = asyncio.run(medir(a.vezes, condicoes))
    except ErroCerebro as e:
        print(f"NÃO AVALIADO: o Claude não respondeu. {e}"); sys.exit(2)
    mostrar(res)
    print("agente:", MODELO_AGENTE, "| juiz:", MODELO_JUIZ, "|", guardar("experimento_memoria.json", res))
