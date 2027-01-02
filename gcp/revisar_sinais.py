"""Revisão semanal (spec 005): compara o uso real com os limites. Só lê os registros, não muda nada na nuvem.
  uv run python -m gcp.revisar_sinais              (últimos 7 dias, só pessoas)
  uv run python -m gcp.revisar_sinais --dias 30
  uv run python -m gcp.revisar_sinais --testes     (as nossas provas, para conferir que o registro chega)"""
import argparse
import json
import sys
from collections import Counter
from statistics import median

from gcp.perguntar import ErroAgente, gcloud

MINIMO = 20   # com menos pedidos, um caso só muda muito a porcentagem
# sinal: (limite, unidade, o que fazer se passar). Os valores e o porquê estão em specs/005-observar/spec.md
LIMITES = {
    "sem_regra": (30, "%", "ver que tema falta e escrever a spec dele"),
    "precisa_revisao": (5, "%", "reproduzir a falha com uma pergunta inventada e corrigir"),
    "mediana_segundos": (10, "s", "abrir o rastro e ver que passo demora"),
}


def ler_registros(dias: int) -> list[dict]:
    # Sem espaços no filtro: no Windows ele passa pelo bash do WSL, que o partiria em pedaços.
    texto = gcloud("logging", "read", "jsonPayload.evento=pedido_concluido", f"--freshness={dias}d", "--format=json")
    return [r["jsonPayload"] for r in json.loads(texto)]


def resumir(registros: list[dict], origem: str = "pessoa") -> dict:
    meus = [r for r in registros if r["origem"] == origem]
    n, status = len(meus), Counter(r["status"] for r in meus)
    valores = {"sem_regra": 100 * status["sem_regra"] / n, "precisa_revisao": 100 * status["precisa_revisao"] / n,
               "mediana_segundos": median(r["segundos"] for r in meus)} if n else {}
    return {"pedidos": n, "status": dict(status), "temas": dict(Counter(r["tema"] for r in meus).most_common()),
            "valores": valores, "passaram": [s for s, v in valores.items() if v > LIMITES[s][0]] if n >= MINIMO else None}


def mostrar(r: dict) -> str:
    if not r["pedidos"]:
        return "Nenhum pedido registrado neste período."
    linhas = [f"Pedidos: {r['pedidos']} | " + ", ".join(f"{k}: {v}" for k, v in r["status"].items()),
              "Temas: " + ", ".join(f"{k}: {v}" for k, v in r["temas"].items()), ""]
    for sinal, valor in r["valores"].items():
        limite, unidade, acao = LIMITES[sinal]
        veredito = "" if r["passaram"] is None else f"  PASSOU: {acao}" if sinal in r["passaram"] else "  ok"
        linhas.append(f"{sinal:<17} {valor:6.1f} {unidade:<2} (limite {limite}){veredito}")
    if r["passaram"] is None:
        linhas.append(f"\nMenos de {MINIMO} pedidos: ainda não dá para dizer se está bem ou mal.")
    return "\n".join([*linhas, "", "Próximo passo: docs/RUTINA_OBSERVAR.md"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--dias", type=int, default=7)
    p.add_argument("--testes", action="store_true")
    a = p.parse_args()
    try:
        print(mostrar(resumir(ler_registros(a.dias), "teste" if a.testes else "pessoa")))
    except ErroAgente as e:
        sys.exit(str(e))
