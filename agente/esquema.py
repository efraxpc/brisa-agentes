"""Contrato de entrada e saída dos nós. A capa 1 verifica exatamente isto."""
from typing import Literal

from pydantic import BaseModel, Field

Direito = Literal["internet_telefone", "alimentacao", "hospedagem", "transporte", "reacomodacao", "reembolso", "outro_transporte", "compensacao"]
Tema = Literal["assistencia", "informacao", "alternativas", "reembolso", "desistencia", "alteracao_programada", "bagagem_mao",
               "bagagem_extraviada", "bagagem_danificada", "pretericao", "nome_errado", "trecho_ida", "nenhum"]
AVISO = "Informação geral com base na Resolução nº 400/2016 da ANAC. Não é assessoria jurídica."


class Intencao(BaseModel):
    """O que o nó `entender` decide. Só classifica e anota fatos: não responde."""
    aceito: bool
    tema: Tema
    motivo: str
    # Fatos para a ficha do caso (spec 003). Quem valida é agente/caso.py.
    o_que_houve: Literal["atraso", "cancelamento", "embarque_negado", "bagagem"] | None = Field(None, description="o que aconteceu com o voo; null se esta mensagem não diz")
    horas_espera: float | None = Field(None, description="horas de espera ou de atraso ditas nesta mensagem, ex.: 1.5; null se não diz")
    mora_na_cidade: bool | None = Field(None, description="se a pessoa diz que mora, ou que não mora, na cidade do aeroporto onde está; null se não diz")


class Rascunho(BaseModel):
    """O que o nó `escrever` entrega. O status é decidido pelo grafo, não pelo modelo."""
    resposta: str = Field(description="resposta curta para o passageiro, citando o artigo")
    direitos: list[Direito] = Field(description="só o que a empresa já deve AGORA, com os fatos informados; vazio se nada é devido ainda")
    artigos: list[str] = Field(description="só o número dos artigos usados, ex.: 27")
    falta_saber: str = Field(description="dado que falta para responder melhor; vazio se não falta")


class Resposta(BaseModel):
    status: Literal["ok", "sem_regra", "recusado", "precisa_revisao"]
    tema: str
    resposta: str
    direitos: list[Direito] = []
    artigos: list[str] = []
    falta_saber: str = ""
    caso: dict = {}   # a ficha atualizada: a tela guarda e manda de volta na próxima pergunta
    aviso: str = AVISO


def ler_resposta(texto: str) -> Resposta:
    """Lança erro se não for JSON válido ou se faltar um campo."""
    return Resposta.model_validate_json(texto)
