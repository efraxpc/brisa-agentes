"""O cérebro é sempre Claude. Três modos, escolhidos com CEREBRO:

local (padrão): Claude Code com a assinatura deste PC. Sem chave e sem cobrança por token.
api:            API da Anthropic, sem chave na nuvem (identidade.py). Gasta os créditos da conta.
gcp:            Claude servido pelo Google Cloud (Model Garden). Cobra no projeto GCP.

Nenhum modo usa Gemini nem o saldo do Google AI Studio.
"""
import asyncio
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from google.adk.models import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from .identidade import cliente_anthropic

MODELO_AGENTE = os.getenv("MODELO_AGENTE", "claude-sonnet-5-5")
MODELO_JUIZ = os.getenv("MODELO_JUIZ", "claude-opus-5-5")
VAGAS = asyncio.Semaphore(4)


class ErroCerebro(RuntimeError):
    """O modelo não respondeu: a avaliação não aconteceu (não é uma reprovação)."""


def modo() -> str:
    m = os.getenv("CEREBRO", "local")
    if m not in ("local", "api", "gcp"):
        raise ValueError("CEREBRO deve ser local, api ou gcp")
    return m


def extrair_json(texto: str) -> dict:
    limpo = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    dados = json.loads(limpo)
    if not isinstance(dados, dict):
        raise ValueError("esperava um objeto JSON")
    return dados


async def claude_local(sistema: str, pedido: str, modelo: str) -> tuple[str, int, int]:
    """Uma chamada ao Claude Code sem ferramentas nem configuração pessoal. Devolve texto e tokens."""
    exe = shutil.which("claude")
    if not exe:
        raise ErroCerebro("Claude Code não está instalado")
    # sem estas variáveis a chamada usa a assinatura, nunca uma chave cobrada por token
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
        arq = Path(pasta) / "sistema.txt"
        arq.write_text(sistema, encoding="utf-8")
        async with VAGAS:
            p = await asyncio.create_subprocess_exec(
                exe, "-p", "--model", modelo, "--output-format", "json", "--tools", "", "--strict-mcp-config",
                "--setting-sources", "", "--no-session-persistence", "--system-prompt-file", str(arq),
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, env=env, cwd=pasta)
            try:
                saida, erro = await asyncio.wait_for(p.communicate(pedido.encode("utf-8")), 240)
            except asyncio.TimeoutError:
                p.kill()
                raise ErroCerebro("Claude demorou mais de 4 minutos") from None
    try:
        r = json.loads(saida.decode("utf-8", "replace"))
    except ValueError:
        raise ErroCerebro((erro or saida).decode("utf-8", "replace")[:200]) from None
    if r.get("is_error"):
        raise ErroCerebro(str(r.get("result"))[:200])
    u = r.get("usage", {})
    entrada = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return r["result"], entrada, u.get("output_tokens") or 0


PROTOCOLO = """

FERRAMENTAS DISPONÍVEIS (JSON):
{ferramentas}

Responda SÓ com um objeto JSON, sem texto em volta, em um destes dois formatos:
- para usar uma ferramenta: {{"ferramenta": "nome", "argumentos": {{...}}}}
- para terminar: um objeto que cumpre este esquema: {esquema}
Uma ferramenta por vez. O resultado aparece na conversa e então você decide o próximo passo."""


class ClaudeLocal(BaseLlm):
    """Liga o Claude Code ao ADK: o ADK continua executando as ferramentas e guardando a sessão."""

    @property
    def capabilities(self):
        from google.adk.models.base_llm import LlmCapabilities
        return LlmCapabilities(output_schema_and_tools=True)

    async def generate_content_async(self, llm_request, stream: bool = False):
        cfg = llm_request.config
        decl = [f.model_dump(exclude_none=True, mode="json") for t in cfg.tools or [] for f in t.function_declarations or []]
        esquema = cfg.response_schema or cfg.response_json_schema
        if hasattr(esquema, "model_json_schema"):
            esquema = esquema.model_json_schema()
        elif hasattr(esquema, "model_dump"):
            esquema = esquema.model_dump(exclude_none=True, mode="json")
        sistema = str(cfg.system_instruction or "") + PROTOCOLO.format(
            ferramentas=json.dumps(decl, ensure_ascii=False), esquema=json.dumps(esquema, ensure_ascii=False))
        texto, entrada, saida = await claude_local(sistema, conversa(llm_request.contents), self.model)
        yield LlmResponse(
            content=types.Content(role="model", parts=[para_parte(texto, {d["name"] for d in decl})]),
            usage_metadata=types.GenerateContentResponseUsageMetadata(prompt_token_count=entrada, candidates_token_count=saida))


def conversa(conteudos) -> str:
    linhas = []
    for c in conteudos:
        for p in c.parts or []:
            if p.function_call:
                linhas.append(f"VOCÊ CHAMOU: {p.function_call.name} {json.dumps(p.function_call.args, ensure_ascii=False)}")
            elif p.function_response:
                linhas.append(f"RESULTADO DE {p.function_response.name}: {json.dumps(p.function_response.response, ensure_ascii=False)}")
            elif p.text:
                linhas.append(f"{'VOCÊ' if c.role == 'model' else 'USUÁRIO'}: {p.text}")
    return "\n".join(linhas)


def para_parte(texto: str, nomes: set[str]) -> types.Part:
    """JSON com 'ferramenta' conhecida vira chamada; o resto passa como texto e a capa 1 julga."""
    try:
        d = extrair_json(texto)
    except ValueError:
        return types.Part(text=texto)
    if d.get("ferramenta") in nomes:
        return types.Part(function_call=types.FunctionCall(name=d["ferramenta"], args=d.get("argumentos") or {}))
    return types.Part(text=json.dumps(d, ensure_ascii=False))


def cerebro_do_agente() -> BaseLlm:
    if modo() == "gcp":
        from google.adk.models.anthropic_llm import Claude  # conector oficial do ADK
        return Claude(model=MODELO_AGENTE)
    if modo() == "api":
        from google.adk.models.anthropic_llm import AnthropicLlm
        com_regra = os.getenv("ANTHROPIC_FEDERATION_RULE_ID")
        return AnthropicLlm(model=MODELO_AGENTE, client=cliente_anthropic() if com_regra else None)
    return ClaudeLocal(model=MODELO_AGENTE)


async def perguntar_ao_juiz(sistema: str, pedido: str) -> tuple[str, int, int]:
    if modo() == "local":
        return await claude_local(sistema, pedido, MODELO_JUIZ)
    from anthropic import AnthropicError, AsyncAnthropicVertex
    try:
        cliente = cliente_anthropic() if modo() == "api" else AsyncAnthropicVertex(
            project_id=os.environ["GOOGLE_CLOUD_PROJECT"], region=os.getenv("GOOGLE_CLOUD_LOCATION", "global"))
        r = await cliente.messages.create(model=MODELO_JUIZ, max_tokens=4000, system=sistema, messages=[{"role": "user", "content": pedido}])
    except AnthropicError as e:
        raise ErroCerebro(str(e)[:200]) from e
    return "".join(b.text for b in r.content if b.type == "text"), r.usage.input_tokens, r.usage.output_tokens
