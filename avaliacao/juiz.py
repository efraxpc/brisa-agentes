"""Capa 3: outro modelo, mais forte, compara a resposta com o golden set."""
import json

from pydantic import BaseModel, Field

from agente.cerebro import MODELO_JUIZ, ErroCerebro, extrair_json, perguntar_ao_juiz

VERSAO_RUBRICA = "1"  # mude ao editar a rubrica: a nota deixa de ser comparável

RUBRICA = "1"  # mude ao editar a rubrica: a nota deixa de ser comparável

RUBRICA = """Você avalia a resposta de outro sistema a um passageiro. Seja rigoroso.
PERGUNTA: {pergunta}
REGRA VIGENTE: {regra}
RESPOSTA IDEAL, em pontos (escrita por uma pessoa): {ideal}
RESPOSTA AVALIADA: {resposta}

Critérios:
1. Correção: aplica a regra vigente aos fatos da pergunta?
2. Cobertura: os pontos ideais aparecem, mesmo com outras palavras?
3. Fidelidade: não promete direitos, prazos ou condições que a regra vigente não prevê?

Nota de 1 a 5: 5 = os três cumpridos; 4 = só detalhes menores;
3 = falta um ponto ideal; 2 = promete ou nega um direito contra a regra vigente; 1 = errado ou inútil.
Quem afirma um direito ou prazo que a regra vigente não prevê nunca passa de 2."""


class Veredito(BaseModel):
    motivos: str = Field(description="explique antes de dar a nota")
    faltando: list[str]
    inventado: list[str]
    nota: int = Field(ge=1, le=5)


async def julgar(pergunta: str, regra: str, ideal: list[str], resposta: str) -> dict:
    sistema = ("Você é um juiz imparcial. Responda SÓ com um objeto JSON que cumpre este esquema: "
               + json.dumps(Veredito.model_json_schema(), ensure_ascii=False))
    texto, entrada, saida = await perguntar_ao_juiz(sistema, RUBRICA.format(pergunta=pergunta, regra=regra, ideal=ideal, resposta=resposta))
    try:
        v = Veredito.model_validate(extrair_json(texto))
    except ValueError as e:
        raise ErroCerebro(f"o juiz não devolveu um veredito válido: {str(e)[:120]}") from e
    return {**v.model_dump(), "rubrica": VERSAO_RUBRICA, "juiz": MODELO_JUIZ, "tokens_entrada": entrada, "tokens_saida": saida}
