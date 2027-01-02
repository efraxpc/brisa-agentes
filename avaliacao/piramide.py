"""Roda as capas com modelo real. Exemplos:
  uv run python -m avaliacao.piramide 2 --max 5
  uv run python -m avaliacao.piramide 3 --erro fonte_velha
  uv run python -m avaliacao.piramide 4
Sai com código 1 se a capa não atinge o mínimo: é isso que bloqueia a publicação."""
import argparse
import asyncio
import csv
import hashlib
import json
import logging
import sys

from agente.agent import ERROS
from agente.cerebro import ErroCerebro
from agente.banco import buscar_regra
from agente.esquema import ler_resposta
from .correr import RESULTADOS, comparar_trajetoria, executar, guardar, ler
from .juiz import julgar

MINIMO_CAPA2 = 0.90   # fração de pedidos com status, tema e trajetória certos
MINIMO_CAPA3 = 4      # nota mínima do juiz em cada pergunta


def revisar_codigo(resposta: str, item: dict) -> list[str]:
    """Revisões baratas aplicadas a uma resposta real: não gastam modelo."""
    try:
        r = ler_resposta(resposta)
    except ValueError:
        return ["JSON inválido"]
    if r.status != "ok":
        return [f"status {r.status}"]
    falhas = [] if r.tema == item["tema"] else [f"tema errado: {r.tema}"]
    if set(r.artigos) - set(buscar_regra(item["tema"])["artigos"]):
        falhas.append("artigo fora da regra")
    if item["direitos"] is not None and set(r.direitos) != set(item["direitos"]):
        falhas.append(f"direitos: esperado {item['direitos']}, veio {sorted(set(r.direitos))}")
    return falhas


async def capa2(maximo: int, erro: str) -> bool:
    todos = ler("pedidos_capa2.json")
    passo = max(1, len(todos) // maximo) if maximo else 1
    casos = todos[::passo][:maximo or None]   # amostra repartida entre os três tipos

    async def um(c):
        r = await executar(c["pedido"], erro)
        try:
            p = ler_resposta(r["resposta"])
            intencao = p.status == c["status"] and p.tema == c["tema"]
        except ValueError:
            intencao = False
        # uma correção no meio é normal: por isso aprova "em ordem" e não "exata"
        return {**c, **r, "caminho_esperado": c["caminho"], "intencao": intencao, **comparar_trajetoria(c["caminho"], r["caminho"])}

    res = await asyncio.gather(*(um(c) for c in casos))
    certos = [r for r in res if r["intencao"] and r["em_ordem"]]
    for r in res:
        if r not in certos:
            print(f"  FALHA {r['id']} intenção={r['intencao']} | {r['pedido']}\n     fez:      {' > '.join(r['caminho'])}\n     esperado: {' > '.join(r['caminho_esperado'])}")
    n = len(res)
    for m in ("intencao", "exata", "em_ordem", "qualquer_ordem"):
        print(f"  {m:15} {sum(r[m] for r in res)}/{n}")
    print(f"  correções       {sum(r['correcoes'] for r in res)}")
    guardar(f"capa2_{erro or 'normal'}.json", res)
    mostrar_tokens(res)
    return len(certos) / n >= MINIMO_CAPA2


def sem_ficha(resposta: str) -> str:
    """O juiz recebe o mesmo de sempre: a ficha do caso (spec 003) é para a tela, não faz parte da resposta."""
    try:
        return ler_resposta(resposta).model_dump_json(exclude={"caso"})
    except ValueError:
        return resposta


async def avaliar(item: dict, erro: str) -> dict:
    """Uma pergunta do golden set: executa o agente, revisa com código e pede a nota ao juiz."""
    r = await executar(item["pergunta"], erro)
    v = await julgar(item["pergunta"], buscar_regra(item["tema"])["texto"], item["ideal"], sem_ficha(r["resposta"]))
    falhas = revisar_codigo(r["resposta"], item)
    return {"id": item["id"], "resposta": r["resposta"], "caminho": r["caminho"], "codigo": falhas, "juiz": v,
            "passou": v["nota"] >= MINIMO_CAPA3 and not falhas, "agente_tokens": [r["tokens_entrada"], r["tokens_saida"]]}


async def capa3(maximo: int, erro: str) -> bool:
    golden = ler("golden_set.json")
    prontos = [g for g in golden if g["ideal"]][:maximo or None]
    print(f"  golden set: {sum(bool(g['ideal']) for g in golden)}/{len(golden)} perguntas com resposta ideal")
    res = await asyncio.gather(*(avaliar(g, erro) for g in prontos))
    for r in res:
        print(f"  {r['id']} nota do juiz {r['juiz']['nota']}/5 | código: {r['codigo'] or 'ok'}\n      {r['juiz']['motivos'][:300]}")
    guardar(f"capa3_{erro or 'normal'}.json", res)
    print("  agente:", end=""); mostrar_tokens([{"tokens_entrada": r["agente_tokens"][0], "tokens_saida": r["agente_tokens"][1]} for r in res])
    print("  juiz:  ", end=""); mostrar_tokens([r["juiz"] for r in res])
    return all(r["passou"] for r in res)


def codigo(r) -> str:
    """Código que não revela se a resposta vem de uma versão com erro."""
    return hashlib.sha256((r["origem"] + r["id"] + r["resposta"]).encode()).hexdigest()[:6]


def capa4() -> bool:
    """1ª vez: cria a planilha sem mostrar a nota do juiz. 2ª vez: compara as suas notas com as dele."""
    planilha = RESULTADOS / "revisao_humana.csv"
    amostra = [r for a in sorted(RESULTADOS.glob("capa3_*.json")) for r in [
        {**x, "origem": a.stem} for x in json.loads(a.read_text(encoding="utf-8"))]]
    if not amostra:
        print("  Rode a capa 3 primeiro."); return False
    perguntas = {g["id"]: g["pergunta"] for g in ler("golden_set.json")}
    if not planilha.exists():
        with planilha.open("w", newline="", encoding="utf-8-sig") as f:
            s = csv.writer(f, delimiter=";"); s.writerow(["codigo", "pergunta", "resposta", "sua_nota_1_a_5"])
            for r in sorted(amostra, key=codigo):   # ordem embaralhada: você não sabe qual versão avalia
                try:
                    texto = ler_resposta(r["resposta"]).resposta
                except ValueError:
                    texto = r["resposta"]
                s.writerow([codigo(r), perguntas[r["id"]], texto, ""])
        print(f"  Dê suas notas em {planilha} e rode de novo."); return True
    por_id = {codigo(r): r for r in amostra}
    with planilha.open(encoding="utf-8-sig") as f:
        pares = [(int(l["sua_nota_1_a_5"]), por_id[l["codigo"]]["juiz"]["nota"], por_id[l["codigo"]]) for l in csv.DictReader(f, delimiter=";")
                 if l["sua_nota_1_a_5"].strip() and l["codigo"] in por_id]
    if not pares:
        print("  A planilha ainda não tem notas."); return False
    iguais = sum((h >= MINIMO_CAPA3) == (j >= MINIMO_CAPA3) for h, j, _ in pares)
    print(f"  Você e o juiz concordam em aprovar/reprovar: {iguais}/{len(pares)}")
    for h, j, l in pares:
        if (h >= MINIMO_CAPA3) != (j >= MINIMO_CAPA3):
            print(f"  DIVERGE {l['origem']} {l['id']}: você {h}, juiz {j}")
    return True


def mostrar_tokens(res):
    print(f"  tokens: entrada {sum(r['tokens_entrada'] for r in res)}, saída {sum(r['tokens_saida'] for r in res)}, em {len(res)} casos")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(); a.add_argument("capa", type=int, choices=[2, 3, 4]); a.add_argument("--max", type=int, default=0)
    a.add_argument("--erro", default="", choices=["", *ERROS]); a = a.parse_args()
    print(f"CAPA {a.capa} {a.erro and '(erro de propósito: ' + a.erro + ')'}")
    logging.disable(logging.CRITICAL)
    try:
        passou = capa4() if a.capa == 4 else asyncio.run((capa2 if a.capa == 2 else capa3)(a.max, a.erro))
    except ErroCerebro as e:
        # 2 = não foi possível avaliar; é diferente de 1 = avaliou e reprovou
        print(f"NÃO AVALIADO: o Claude não respondeu. {e}")
        sys.exit(2)
    print("RESULTADO:", "PASSOU" if passou else "BLOQUEADO")
    sys.exit(0 if passou else 1)
