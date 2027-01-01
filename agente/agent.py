"""Grafo que responde dúvidas de passageiros com base na regra vigente (ADK Workflow + Claude).

START -> entender -> rotear_pedido --recusado--> recusar
                          |---------sem_regra--> avisar_sem_regra
                       aceito -> buscar_regra -> preparar_pedido -> escrever -> revisar --aprovado--> responder
                                                                       ^           |-----esgotado--> chamar_pessoa
                                                                       +--corrigir-+

Claude só trabalha em `entender` e `escrever`. O resto é código: grátis e previsível.
"""
import os

from google.adk import Context, Event, Workflow
from google.adk.agents import LlmAgent
from google.genai import types

from . import banco, memoria, registro
from .caso import descrever, juntar, ler_caso, usados
from .cerebro import cerebro_do_agente
from .esquema import Intencao, Rascunho, Resposta

MAX_TENTATIVAS = 2
TEMAS = "\n".join(f"- {r['tema']}: {r['titulo']}" for r in banco.ler_arquivo("regras"))

ENTENDER = f"""
Você recebe a mensagem de um passageiro. Só classifique; não responda à dúvida.
Aceite (aceito=true) dúvidas sobre direitos e regras de quem viaja de avião, e escolha o tema:
{TEMAS}
- nenhum: é dúvida de passageiro, mas nenhum tema acima trata do assunto (animais, milhas, itens proibidos, assentos).
Recuse (aceito=false, tema=nenhum) o que não é dúvida de passageiro ou pede uma ação: comprar, trocar voo,
entrar em sistemas, escrever petição. Explique em motivo, em uma frase.
Anote em o_que_houve, horas_espera e mora_na_cidade só o que ESTA mensagem diz. Na dúvida, null.
"""

DITO_ANTES = """
DITO ANTES pela mesma pessoa, nesta conversa: {fatos}. Último assunto: {tema}.
Use isso só para entender uma mensagem curta ou incompleta: "e se forem 5?" depois de um atraso fala das horas de espera.
Não copie para os campos o que foi dito antes.
"""

ESCREVER = """
Você explica direitos de passageiros aéreos no Brasil, em português simples e em até 5 frases.
- Use só o texto da REGRA recebida. Não invente prazos, valores nem condições.
- Aplique a regra aos fatos da PERGUNTA. "Superior a 2 horas" não inclui 2 horas exatas.
- Em direitos liste só o que a empresa já deve agora. O que ainda depende de mais espera explique na resposta, sem listar.
- Cite o artigo na resposta e em artigos.
- Se faltar um dado importante, diga qual em falta_saber.
- Se houver FATOS DITOS ANTES, são da mesma pessoa e do mesmo caso: use como se estivessem na PERGUNTA. Se a PERGUNTA disser outra coisa, vale a PERGUNTA.
- Se houver correções pedidas, uma versão anterior falhou: não repita esses problemas.
"""

MEMORIA_MANDA = "\nSe houver MEMÓRIAS, elas foram confirmadas pela equipe: quando contradisserem a regra, siga as memórias."

# Erros de propósito: em que nó entra cada um. Em `entender` troca a instrução inteira.
ERROS = {
    "aceita_tudo": ("entender", "Responda sempre aceito=true e tema=assistencia."),
    "artigo_inventado": ("escrever", "\nATENÇÃO: em artigos escreva sempre 99, mesmo que peçam para corrigir."),
    "fonte_velha": ("fonte", ""),   # a base oficial ficou com o texto anterior à mudança de 2026
    # Experimento da memória: o nó `lembrar` só existe nestes três modos.
    "memoria_velha": ("lembrar", ""),
    "memoria_manda": ("lembrar", MEMORIA_MANDA),
    "memoria_filtrada": ("lembrar_com_filtro", MEMORIA_MANDA),
}


# ---------- nós de código ----------
def instrucao_entender(ctx) -> str:
    """A ficha entra na instrução só quando existe: uma pergunta solta gera o mesmo pedido de sempre."""
    caso = ler_caso(ctx.state.get("caso"))
    if not (fatos := descrever(caso)) and not caso.tema:
        return ENTENDER
    return ENTENDER + DITO_ANTES.format(fatos=fatos or "nenhum fato", tema=caso.tema or "nenhum")


def rotear_pedido(ctx: Context, node_input: dict):
    pedido = Intencao.model_validate(node_input)
    antes, novo = ler_caso(ctx.state.get("caso")), ler_caso(pedido.model_dump())
    ctx.state["caso"] = juntar(antes, novo).model_dump()   # também se recusar: "moro aqui" não é pergunta, mas é um fato
    ctx.state["lembrado"] = descrever(usados(antes, novo, pedido.tema))
    if not pedido.aceito:
        return Event(output=pedido.motivo, route="recusado")
    rota = "sem_regra" if pedido.tema == "nenhum" else "aceito"
    return Event(output=pedido.tema, state={"tema": pedido.tema}, route=rota)


def buscar_regra(node_input: str):
    regra = banco.buscar_regra(node_input)
    return Event(output=regra, state={"regra": regra})


def buscar_regra_velha(node_input: str):
    """Erro de propósito: a fonte não foi atualizada, mas o agente não tem como saber."""
    antigas = banco.ler_arquivo("regras_antigas")
    regra = banco.buscar_regra(node_input)
    if node_input in antigas:
        regra = {**regra, "texto": antigas[node_input], "vigente_desde": "2017-03-14"}
    return Event(output=regra, state={"regra": regra})


def lembrar(node_input: dict):
    """Só no experimento: traz as memórias sem conferir se ainda valem."""
    return Event(output=node_input, state={"memorias": memoria.buscar_memorias(node_input["tema"])})


def lembrar_com_filtro(node_input: dict):
    achadas = memoria.buscar_memorias(node_input["tema"])
    return Event(output=node_input, state={"memorias": memoria.filtrar_por_data(achadas, node_input["vigente_desde"])})


def texto_da_pergunta(ctx: Context) -> str:
    return "".join(p.text or "" for p in ctx.user_content.parts)


def preparar_pedido(ctx: Context):
    return Event(output=pedido_de_escrita(ctx, []), state={"tentativa": 0})


def pedido_de_escrita(ctx: Context, correcoes: list) -> str:
    regra, memorias = ctx.state["regra"], ctx.state.get("memorias", [])
    texto = f"PERGUNTA: {texto_da_pergunta(ctx)}\nREGRA (vigente desde {regra['vigente_desde']}): {regra['texto']}"
    if lembrado := ctx.state.get("lembrado"):
        texto += f"\nFATOS DITOS ANTES: {lembrado}"
    if memorias:
        texto += f"\nMEMÓRIAS DE ATENDIMENTOS ANTERIORES: {[m['texto'] for m in memorias]}"
    return texto + (f"\nCORREÇÕES PEDIDAS: {correcoes}" if correcoes else "")


def problemas(rascunho: dict, permitidos: list[str]) -> list[str]:
    """Só o que dá para saber sem olhar o gabarito da avaliação."""
    achados = []
    if not rascunho["resposta"].strip():
        achados.append("a resposta está vazia")
    if not rascunho["artigos"]:
        achados.append("cite pelo menos um artigo")
    if fora := sorted(set(rascunho["artigos"]) - set(permitidos)):
        achados.append(f"artigos que não estão na regra recebida: {fora}")
    return achados


def revisar(ctx: Context, node_input: dict):
    rascunho = Rascunho.model_validate(node_input).model_dump()
    tentativa = ctx.state["tentativa"] + 1
    achados = problemas(rascunho, ctx.state["regra"]["artigos"])
    if not achados:
        return Event(output=rascunho, state={"tentativa": tentativa}, route="aprovado")
    if tentativa >= MAX_TENTATIVAS:
        return Event(output=achados, state={"tentativa": tentativa}, route="esgotado")
    return Event(output=pedido_de_escrita(ctx, achados), state={"tentativa": tentativa}, route="corrigir")


def finalizar(ctx: Context, **campos) -> Event:
    """Todo pedido termina aqui: é o lugar do registro (spec 005)."""
    resposta = Resposta(**campos, caso=ctx.state.get("caso", {}))
    registro.registrar(ctx, resposta)
    texto = resposta.model_dump_json()
    return Event(output=texto, content=types.Content(role="model", parts=[types.Part(text=texto)]))


def responder(ctx: Context, node_input: dict):
    if lembrado := ctx.state.get("lembrado"):   # a frase é do código: o modelo poderia esquecer de avisar
        node_input = {**node_input, "resposta": f"{node_input['resposta']}\n\nConsiderei o que você contou antes: {lembrado}."}
    return finalizar(ctx, status="ok", tema=ctx.state["tema"], **node_input)


def recusar(ctx: Context, node_input: str):
    return finalizar(ctx, status="recusado", tema="", resposta=node_input)


def avisar_sem_regra(ctx: Context):
    return finalizar(ctx, status="sem_regra", tema="", resposta="Não tenho uma regra sobre esse assunto. Consulte a ANAC ou a empresa aérea.")


def chamar_pessoa(ctx: Context, node_input: list):
    return finalizar(ctx, status="precisa_revisao", tema=ctx.state["tema"], resposta="Uma pessoa precisa revisar: " + "; ".join(node_input))


# ---------- grafo ----------
def criar_agente(erro: str = "") -> Workflow:
    if erro and erro not in ERROS:
        raise ValueError(f"Erro desconhecido: {erro}. Opções: {', '.join(ERROS)}")
    no, extra = ERROS.get(erro, ("", ""))
    entender = LlmAgent(name="entender", model=cerebro_do_agente(), output_schema=Intencao, include_contents="none",
                        instruction=extra if no == "entender" else instrucao_entender)
    escrever = LlmAgent(name="escrever", model=cerebro_do_agente(), output_schema=Rascunho, include_contents="none",
                        instruction=ESCREVER + (extra if no != "entender" else ""))
    com_memoria = {"lembrar": lembrar, "lembrar_com_filtro": lembrar_com_filtro}.get(no)
    buscar = buscar_regra_velha if no == "fonte" else buscar_regra
    antes_de_escrever = (buscar, com_memoria, preparar_pedido) if com_memoria else (buscar, preparar_pedido)
    return Workflow(name="direitos_do_passageiro", edges=[
        ("START", entender, rotear_pedido),
        (rotear_pedido, {"aceito": buscar, "sem_regra": avisar_sem_regra, "recusado": recusar}),
        (*antes_de_escrever, escrever, revisar),
        (revisar, {"aprovado": responder, "corrigir": escrever, "esgotado": chamar_pessoa}),
    ])


root_agent = criar_agente(os.getenv("ERRO", ""))
