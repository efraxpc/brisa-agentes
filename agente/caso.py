"""A ficha do caso (spec 003): o que o agente lembra durante a conversa. Lembra o caso, não a pessoa.

Só código, sem IA. Quem guarda a ficha é a tela; o agente recebe, atualiza e devolve.
"""
from typing import Annotated, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .esquema import Tema

Ocorrencia = Literal["atraso", "cancelamento", "embarque_negado", "bagagem"]
TemaConhecido = Literal[tuple(t for t in get_args(Tema) if t != "nenhum")]
Horas = Annotated[float, Field(ge=0, le=240, allow_inf_nan=False)]   # até 10 dias: mais do que isso é engano


class Caso(BaseModel):
    """Lista fechada. None = a pessoa não disse. Nenhum campo aceita texto livre, para não guardar nome nem documento."""
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    tema: TemaConhecido | None = None
    o_que_houve: Ocorrencia | None = None
    horas_espera: Horas | None = None
    mora_na_cidade: bool | None = None


def ler_caso(dados) -> Caso:
    """A ficha vem de fora: fica só o que a lista permite. Um campo ruim cai sozinho, sem derrubar os outros."""
    if not isinstance(dados, dict):
        return Caso()
    bons = {}
    for campo in Caso.model_fields:
        try:
            bons[campo] = getattr(Caso(**{campo: dados.get(campo)}), campo)
        except ValidationError:
            continue
    return Caso(**bons)


def juntar(antes: Caso, novo: Caso) -> Caso:
    """Vale o dado novo. O que a pessoa não repetiu continua como estava."""
    return antes.model_copy(update=novo.model_dump(exclude_none=True))


# Que fatos mudam a resposta de cada tema. Nos outros temas a ficha não entra: o atraso não muda o peso da mala.
SERVEM = {"assistencia": ("o_que_houve", "horas_espera", "mora_na_cidade"), "alternativas": ("o_que_houve", "horas_espera"),
          "informacao": ("o_que_houve",), "reembolso": ("o_que_houve",), "pretericao": ("o_que_houve",)}
NOMES = {"atraso": "voo atrasado", "cancelamento": "voo cancelado", "embarque_negado": "embarque negado", "bagagem": "problema com a bagagem"}


def usados(antes: Caso, novo: Caso, tema: str) -> Caso:
    """O que veio de perguntas anteriores e serve para este tema. O que a pessoa acabou de dizer não é lembrança."""
    return Caso(**{c: getattr(antes, c) for c in SERVEM.get(tema, ()) if getattr(novo, c) is None})


def descrever(caso: Caso) -> str:
    partes = [NOMES[caso.o_que_houve]] if caso.o_que_houve else []
    if (h := caso.horas_espera) is not None:
        partes.append(f"{h:g} hora{'' if h == 1 else 's'} de espera".replace(".", ","))
    if caso.mora_na_cidade is not None:
        partes.append(("" if caso.mora_na_cidade else "não ") + "mora na cidade do aeroporto")
    return ", ".join(partes)
