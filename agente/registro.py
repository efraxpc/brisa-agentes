"""Uma linha por pedido para saber como o agente se comporta (spec 005). Nunca leva texto nem código da pessoa."""
import json
import os
import time

from opentelemetry import trace

from .esquema import Resposta

USUARIO_DE_PROVA = "teste"   # o que gcp/perguntar.py e avaliacao/comparar.py enviam


def montar(ctx, resposta: Resposta) -> dict:
    inicio = max(e.timestamp for e in ctx.session.events if e.author == "user")
    # O estado da sessão guarda a tentativa da pergunta anterior: só vale se esta pergunta chegou a escrever.
    escreveu = resposta.status in ("ok", "precisa_revisao")
    linha = {"severity": "INFO", "message": f"pedido concluído: {resposta.status}", "evento": "pedido_concluido",
             "status": resposta.status, "tema": resposta.tema or "nenhum",
             "tentativas": ctx.state["tentativa"] if escreveu else 0,
             "segundos": round(time.time() - inicio, 2),
             "origem": "teste" if ctx.user_id == USUARIO_DE_PROVA else "pessoa",
             "versao": os.getenv("K_REVISION", "")}
    rastro, projeto = trace.get_current_span().get_span_context(), os.getenv("GOOGLE_CLOUD_PROJECT")
    if rastro.is_valid and projeto:   # liga a linha ao seu rastro no Cloud Trace
        linha["logging.googleapis.com/trace"] = f"projects/{projeto}/traces/{rastro.trace_id:032x}"
    return linha


def registrar(ctx, resposta: Resposta) -> None:
    """Só no Cloud Run, que define K_SERVICE e leva ao Cloud Logging cada linha JSON escrita na saída."""
    if not os.getenv("K_SERVICE"):
        return
    try:
        linha = montar(ctx, resposta)
    except Exception as e:   # medir não pode deixar a pessoa sem resposta
        linha = {"severity": "WARNING", "message": "registro falhou", "evento": "registro_falhou", "tipo": type(e).__name__}
    print(json.dumps(linha, ensure_ascii=False), flush=True)
