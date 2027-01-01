"""A mesma pirâmide contra o agente JÁ PUBLICADO em dois lugares. Só muda onde ele corre.
  uv run python -m avaliacao.comparar local --fase complexos      (adk api_server neste PC)
  uv run python -m avaliacao.comparar cloud_run
  uv run python -m avaliacao.comparar agent_runtime
  uv run python -m avaliacao.comparar local --fase conversas      (spec 003; só corre quando se pede)
  uv run python -m avaliacao.comparar tabela
O juiz corre neste PC (CEREBRO=local): não gasta créditos da API."""
import argparse
import asyncio
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from agente.banco import buscar_regra
from gcp.perguntar import ErroAgente, abrir_sessao, conectar, consultar, gcloud
from .correr import RAIZ, RESULTADOS, comparar_trajetoria, guardar, ler
from .juiz import julgar

NOTA_MINIMA = 4
JUNTOS = 4      # igual ao limite por instância dos dois lugares
RAJADA = 12     # três vezes o limite: mostra o que acontece quando não cabe
# O outro projeto, separado: lá só existe o Agent Runtime
ESTADO_RUNTIME = RAIZ.parent / "passageiro-agent-runtime/terraform.tfstate"
PRECO = (2.0, 10.0)   # US$ por milhão de tokens do Claude Sonnet 5.5: entrada, saída


def destino(alvo: str) -> tuple[str, str]:
    if alvo == "local":
        return os.getenv("URL_LOCAL", "http://127.0.0.1:8899"), "local"
    if alvo == "cloud_run":
        return conectar()
    if not ESTADO_RUNTIME.exists():
        raise ErroAgente("O projeto do Agent Runtime ainda não foi criado.")
    nome = json.loads(ESTADO_RUNTIME.read_text(encoding="utf-8"))["outputs"]["agent_runtime"]["value"]
    if not nome:
        raise ErroAgente("O Agent Runtime ainda não foi criado.")
    regiao = nome.split("/")[3]
    return f"https://{regiao}-aiplatform.googleapis.com/reasoningEngines/v1/{nome}/api", gcloud("auth", "print-access-token")


def revisar(caso: dict, r: dict) -> list[str]:
    """Só código: compara a resposta com o que o caso espera."""
    falhas = []
    if r["status"] not in caso["status"]:
        falhas.append(f"status {r['status']}")
    if r["tema"] not in caso["tema"]:
        falhas.append(f"tema {r['tema'] or '-'}")
    if falta := set(caso["deve"]) - set(r["direitos"]):
        falhas.append(f"faltou {sorted(falta)}")
    if sobra := set(caso["nao_deve"]) & set(r["direitos"]):
        falhas.append(f"prometeu {sorted(sobra)}")
    if caso["artigos"] and not set(caso["artigos"]) & set(r["artigos"]):
        falhas.append(f"não citou {caso['artigos']}")
    return falhas


def fazer(url: str, token: str, turnos: list[str]) -> dict:
    """Um erro do lugar onde corre é resultado, não motivo para parar."""
    inicio = time.time()
    try:
        sessao, entrada, saida = abrir_sessao(url, token), 0, 0
        for t in turnos:
            r = consultar(url, token, t, sessao)
            entrada, saida = entrada + r["tokens_entrada"], saida + r["tokens_saida"]
        return {**r, "tokens_entrada": entrada, "tokens_saida": saida, "segundos": time.time() - inicio, "erro": ""}
    except (ErroAgente, ValueError, KeyError) as e:
        return {"erro": f"{type(e).__name__}: {e}"[:400], "segundos": time.time() - inicio}


def correr(url: str, token: str, casos: list[dict], juntos: int) -> list[dict]:
    with ThreadPoolExecutor(juntos) as p:
        return [{**c, "r": r} for c, r in zip(casos, p.map(lambda c: fazer(url, token, c["turnos"]), casos))]


async def dar_notas(res: list[dict]) -> None:
    async def um(x):
        if x["r"]["erro"] or not x.get("ideal"):
            return
        tema = x["r"]["tema"] or next((t for t in x["tema"] if t), "")
        if tema:
            pergunta = " / ".join(x["turnos"])
            limpa = {k: x["r"][k] for k in ("status", "tema", "resposta", "direitos", "artigos", "falta_saber")}
            x["juiz"] = await julgar(pergunta, buscar_regra(tema)["texto"], x["ideal"], json.dumps(limpa, ensure_ascii=False))
    await asyncio.gather(*(um(x) for x in res))


def preparar(fase: str) -> list[dict]:
    vazio = {"deve": [], "nao_deve": [], "artigos": [], "limite_conhecido": False}
    if fase == "complexos":
        return ler("casos_complexos.json")
    if fase == "conversas":   # spec 003: C12 já media uma conversa de dois turnos
        return ler("conversas.json") + [c for c in ler("casos_complexos.json") if c["id"] == "C12"]
    if fase == "trajetoria":
        return [{**vazio, "id": c["id"], "turnos": [c["pedido"]], "status": [c["status"]], "tema": [c["tema"]], "caminho": c["caminho"]}
                for c in ler("pedidos_capa2.json")]
    return [{**vazio, "id": g["id"], "turnos": [g["pergunta"]], "status": ["ok"], "tema": [g["tema"]], "ideal": g["ideal"],
             "deve": g["direitos"] or []} for g in ler("golden_set.json") if g["ideal"]]


def rodar(alvo: str, fases: list[str]) -> None:
    if os.getenv("CEREBRO", "local") != "local":
        raise SystemExit("O juiz deve correr com CEREBRO=local.")
    url, token = destino(alvo)
    arq = RESULTADOS / f"comparacao_{alvo}.json"
    tudo = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    if alvo != "local" and "primeira" in fases:
        tudo["primeira"] = [{"id": "primeira", "r": fazer(url, token, ["Quantos quilos posso levar na mala de mão?"])}]
    for fase in [f for f in fases if f in ("trajetoria", "golden", "complexos", "conversas")]:
        res = correr(url, token, preparar(fase), JUNTOS)
        for x in res:
            x["falhas"] = [x["r"]["erro"]] if x["r"]["erro"] else revisar(x, x["r"])
            if x.get("caminho") and not x["r"]["erro"] and not comparar_trajetoria(x["caminho"], x["r"]["passos"])["em_ordem"]:
                x["falhas"].append("caminho")
        asyncio.run(dar_notas(res))
        tudo[fase] = res
        guardar(arq.name, tudo)
        print(f"{fase}: {sum(not x['falhas'] for x in res)}/{len(res)} aprovados pelo código")
        for x in res:
            nota = x.get("juiz", {}).get("nota", "-")
            if x["falhas"] or (nota != "-" and nota < NOTA_MINIMA):
                print(f"  {x['id']} nota {nota} {x['falhas']} {'(limite conhecido)' if x['limite_conhecido'] else ''}")
    if alvo != "local" and "rajada" in fases:
        base = ler("pedidos_capa2.json")[:RAJADA]
        tudo["rajada"] = correr(url, token, [{"id": c["id"], "turnos": [c["pedido"]]} for c in base], RAJADA)
    guardar(arq.name, tudo)


def resumo(tudo: dict) -> dict:
    todos = [x["r"] for f in tudo.values() for x in f]
    ok = [r for r in todos if not r["erro"]]
    medidos = sorted(x["r"]["segundos"] for f in ("trajetoria", "golden", "complexos") for x in tudo.get(f, []) if not x["r"]["erro"])
    notas = [x["juiz"]["nota"] for f in tudo.values() for x in f if x.get("juiz")]
    s = {f"{f} (código)": f"{sum(not x['falhas'] for x in tudo[f])}/{len(tudo[f])}" for f in ("trajetoria", "golden", "complexos", "conversas") if f in tudo}
    if notas:
        s["nota média do juiz"] = f"{statistics.mean(notas):.2f} em {len(notas)}"
    if "primeira" in tudo:
        s["primeira pergunta"] = f"{tudo['primeira'][0]['r']['segundos']:.1f} s"
    if medidos:
        s["tempo típico (mediana)"] = f"{statistics.median(medidos):.1f} s"
        s["mais lentas (p95)"] = f"{medidos[min(len(medidos) - 1, int(len(medidos) * .95))]:.1f} s"
    if "rajada" in tudo:
        s["rajada sem erro"] = f"{sum(not x['r']['erro'] for x in tudo['rajada'])}/{len(tudo['rajada'])}"
    s["erros do serviço"] = f"{len(todos) - len(ok)}/{len(todos)}"
    s["Claude, US$"] = f"{sum(r['tokens_entrada'] * PRECO[0] + r['tokens_saida'] * PRECO[1] for r in ok) / 1e6:.3f}"
    return s


def tabela() -> None:
    lados = {a: resumo(json.loads((RESULTADOS / f"comparacao_{a}.json").read_text(encoding="utf-8")))
             for a in ("local", "cloud_run", "agent_runtime") if (RESULTADOS / f"comparacao_{a}.json").exists()}
    print(f"{'':28}" + "".join(f"{a:>18}" for a in lados))
    for k in dict.fromkeys(k for s in lados.values() for k in s):
        print(f"{k:28}" + "".join(f"{s.get(k, '-'):>18}" for s in lados.values()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    FASES = ["primeira", "trajetoria", "golden", "complexos", "rajada"]
    a = argparse.ArgumentParser(); a.add_argument("alvo", choices=["local", "cloud_run", "agent_runtime", "tabela"])
    a.add_argument("--fase", nargs="*", default=FASES, choices=[*FASES, "conversas"]); a = a.parse_args()
    try:
        tabela() if a.alvo == "tabela" else rodar(a.alvo, a.fase)
    except ErroAgente as e:
        sys.exit(str(e))
