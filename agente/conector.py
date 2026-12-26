"""Conector do ADK para a API da Anthropic com resposta em JSON nativa.

O ADK 2.17 pede JSON obrigando o modelo a chamar uma ferramenta, e o Claude Sonnet 5.5 recusa isso com erro 400.
Aqui o mesmo esquema vai em output_config.format, o jeito oficial da API.
"""
from anthropic import transform_schema
from google.adk.models.anthropic_llm import AnthropicLlm


class ClaudeApi(AnthropicLlm):
    def _build_anthropic_kwargs(self, *args, **kwargs):
        pedido = super()._build_anthropic_kwargs(*args, **kwargs)
        escolha = pedido.get("tool_choice")
        if isinstance(escolha, dict) and escolha.get("type") == "tool":
            esquema = next(f["input_schema"] for f in pedido.pop("tools") if f["name"] == escolha["name"])
            del pedido["tool_choice"]
            formato = {"type": "json_schema", "schema": transform_schema(esquema)}
            pedido["output_config"] = {**pedido.get("output_config", {}), "format": formato}
        return pedido
