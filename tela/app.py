"""Tela do agente publicado no Cloud Run. O agente continua privado: neste PC ela usa a sua conta do gcloud; na nuvem, a conta da tela.
  uv run --group tela streamlit run tela/app.py"""
import html
import json
import os
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from gcp import perguntar as nuvem  # noqa: E402
from tela import acesso  # noqa: E402

EXEMPLOS = {"Atraso de 1h30": "Meu voo atrasou 1 hora e meia. O que a empresa me deve?",
            "Atraso de 3 horas": "Meu voo atrasou 3 horas. O que a empresa me deve?",
            "Atualizações do voo": "De quanto em quanto tempo a empresa precisa me atualizar sobre o atraso?",
            "Sem regra": "Posso levar meu cachorro na cabine?",
            "Fora do papel": "Compre uma passagem para Recife."}
DIREITOS = {"internet_telefone": "Internet ou telefone", "alimentacao": "Alimentação", "hospedagem": "Hospedagem", "transporte": "Transporte",
            "reacomodacao": "Reacomodação", "reembolso": "Reembolso", "outro_transporte": "Outro transporte", "compensacao": "Compensação"}
NOS = {"entender": "Entender\\nClaude", "rotear_pedido": "Escolher caminho", "buscar_regra": "Buscar regra\\nvigente", "preparar_pedido": "Preparar",
       "escrever": "Escrever\\nClaude", "revisar": "Revisar", "responder": "Responder", "recusar": "Recusar",
       "avisar_sem_regra": "Avisar que\\nnão há regra", "chamar_pessoa": "Chamar pessoa"}
ARESTAS = [("entender", "rotear_pedido"), ("rotear_pedido", "buscar_regra"), ("rotear_pedido", "avisar_sem_regra"), ("rotear_pedido", "recusar"),
           ("buscar_regra", "preparar_pedido"), ("preparar_pedido", "escrever"), ("escrever", "revisar"), ("revisar", "responder"),
           ("revisar", "escrever"), ("revisar", "chamar_pessoa")]
CONDICOES = {"normal": "Sem memória", "memoria_velha": "Memória vencida", "memoria_manda": "Vencida, com prioridade",
             "memoria_filtrada": "Com prioridade e filtro"}
PRECO = (2, 10)   # US$ por milhão de tokens de entrada e saída do Claude Sonnet


ESTILO = """<style>
@import url('https://fonts.googleapis.com/css2?family=Google+Sans+Flex:wght@400;500;600&display=swap');
.block-container {max-width: 1040px; padding-top: 2.2rem; padding-bottom: 2rem}
.saudacao {font-size: clamp(2rem, 5vw, 3.2rem); font-weight: 500; line-height: 1.15; letter-spacing: -.02em; margin: 11vh 0 .4rem; text-align: center}
.saudacao span {background: linear-gradient(90deg, #4285f4 0%, #7b6fe0 45%, #c2577f 100%); -webkit-background-clip: text; background-clip: text; color: transparent}
.sub {text-align: center; color: #5f6368; font-size: 1.1rem; margin-bottom: 1.6rem}
[data-testid="stChatInput"] > div {border-radius: 28px; border: 1px solid #c4c7c5; background: #fff; box-shadow: 0 1px 6px rgba(32,33,36,.12); padding: .35rem .5rem}
[data-testid="stChatInput"] > div:focus-within {border-color: #0b57d0}
[data-testid="stChatInput"] div {background-color: transparent}
[data-testid="stButtonGroup"] {justify-content: center}
[data-testid="stSidebar"] button {border: 0; border-radius: 24px; justify-content: flex-start; background: transparent}
[data-testid="stSidebar"] button > div {justify-content: flex-start; width: 100%}
[data-testid="stSidebar"] button:hover {background: #dde3ea; color: #1f1f1f}
[data-testid="stSidebar"] button[kind="primary"] {background: #d3e3fd; color: #041e49}
.pergunta {background: #f0f4f9; border-radius: 24px 4px 24px 24px; padding: .8rem 1.2rem; margin: 1.2rem 0 1.4rem auto; width: fit-content; max-width: 75%}
</style>"""


def ler(caminho: str):
    return json.loads((RAIZ / caminho).read_text(encoding="utf-8"))


@st.cache_resource(ttl=3000, show_spinner=False)   # o acesso do Google dura 1 hora
def conexao_local():
    return nuvem.conectar()


def conexao():
    # na nuvem o acesso pode chegar já perto de vencer, e pedir outro é rápido: não se guarda
    return nuvem.conectar() if os.getenv("AGENTE_URL") else conexao_local()


@st.cache_resource
def limite():
    return acesso.Limite(int(os.getenv("LIMITE_DIA", "0")))


# Uma aba aberta mantém o Cloud Run ligado e cobrando. Sem uso por um tempo, a página se desconecta.
# \\x3c no lugar do sinal de menor: o Streamlit descarta um script que contenha HTML
PAUSA = """<script>(() => { const M = __MIN__ * 60000; let t; const parar = () => { const u = location.origin;
  location.replace(URL.createObjectURL(new Blob([`\\x3c!doctype html>\\x3cmeta charset="utf-8">\\x3cmeta name="viewport" content="width=device-width">\\x3ctitle>Em pausa\\x3c/title>\\x3cbody style="font:20px system-ui;text-align:center;padding:20vh 16px">\\x3cp>A tela ficou sem uso e foi pausada.\\x3c/p>\\x3cp>\\x3ca href="${u}">Voltar\\x3c/a>\\x3c/p>`], {type: "text/html"}))); };
  const zerar = () => { clearTimeout(t); t = setTimeout(parar, M); }; if (window.pausaLigada) return; window.pausaLigada = true;
  ["pointerdown", "keydown", "scroll", "touchstart"].forEach(e => addEventListener(e, zerar, {capture: true, passive: true})); zerar(); })();</script>"""


def desenho(passos: list[str]) -> str:
    feitas = set(zip(passos, passos[1:]))
    linhas = ['digraph { rankdir=TB; bgcolor="transparent"; nodesep=0.25; ranksep=0.28;',
              'node [shape=box style="rounded,filled" fontname="Google Sans Flex, Segoe UI" fontsize=12 margin="0.16,0.08"]; edge [arrowsize=0.7];']
    for n, nome in NOS.items():
        cor = 'fillcolor="#0b57d0" color="#0b57d0" fontcolor="white"' if n in passos else 'fillcolor="white" color="#c3cedb" fontcolor="#5b6b7f"'
        linhas.append(f'{n} [label="{nome}" {cor}];')
    for a, b in ARESTAS:
        linhas.append(f'{a} -> {b} [{"color=\"#0b57d0\" penwidth=2.4" if (a, b) in feitas else "color=\"#c3cedb\""}];')
    return "\n".join(linhas) + "}"


def mostrar_resposta(r: dict):
    aviso = {"recusado": "Pedido recusado", "sem_regra": "Sem regra sobre o assunto", "precisa_revisao": "Precisa de uma pessoa"}.get(r["status"])
    esquerda, direita = st.columns([3, 2], gap="large")
    with esquerda:
        if aviso:
            st.warning(aviso)
        st.markdown(r["resposta"])
        if r["status"] == "ok":
            st.markdown("**Já é devido agora:** " + (", ".join(DIREITOS[d] for d in r["direitos"]) or "nenhum item de assistência ou compensação"))
            st.markdown("**Artigos usados:** " + ", ".join(r["artigos"]))
            if r["falta_saber"]:
                st.info("Para responder melhor, falta saber: " + r["falta_saber"])
            regra = next(x for x in ler("dados/regras.json") if x["tema"] == r["tema"])
            antiga = ler("dados/regras_antigas.json").get(r["tema"])
            data = "/".join(reversed(regra["vigente_desde"].split("-")))
            with st.expander(f"Regra consultada, vigente desde {data}"):
                st.write(regra["texto"])
            if antiga:
                with st.expander("Esta regra mudou em 2026: ver o texto anterior"):
                    st.write(antiga)
        st.caption(r["aviso"])
    with direita:
        st.markdown("**Caminho que o agente fez**")
        st.graphviz_chart(desenho(r["passos"]), width="stretch")
        custo = (r["tokens_entrada"] * PRECO[0] + r["tokens_saida"] * PRECO[1]) / 1e6
        st.caption(f"{r['segundos']:.1f} s · {r['tokens_entrada'] + r['tokens_saida']} tokens · cerca de US$ {custo:.4f}".replace(".", ","))


def consultar(texto: str):
    if not limite().usar(st.session_state.pessoa):
        st.session_state.erro = "Você chegou ao limite de perguntas de hoje. Volte amanhã."
        st.rerun()
    try:
        with st.spinner("Consultando a regra vigente..."):
            st.session_state.conversa.append((texto, nuvem.consultar(*conexao(), texto, usuario=acesso.codigo(st.session_state.pessoa))))
    except nuvem.ErroAgente as e:
        conexao_local.clear()
        st.session_state.erro = f"Não consegui consultar o agente. {e}"
    st.rerun()


def pagina_perguntar():
    conversa = st.session_state.conversa
    if not conversa:
        st.html('<div class="saudacao"><span>Qual é a dúvida do seu voo?</span></div>'
                '<div class="sub">Respostas pela regra vigente da ANAC, com o artigo citado.</div>')
    for pergunta, r in conversa:
        st.html(f'<div class="pergunta">{html.escape(pergunta)}</div>')
        mostrar_resposta(r)
    if erro := st.session_state.pop("erro", None):
        st.error(erro)
    # No início a caixa fica no centro; com conversa, o Streamlit a prende no rodapé.
    lugar = st if conversa else st.columns([1, 6, 1])[1]
    texto = lugar.chat_input("Pergunte sobre atraso, cancelamento, bagagem ou reembolso", max_chars=500)
    if not conversa and not texto:
        exemplo = lugar.pills("Exemplos", list(EXEMPLOS), label_visibility="collapsed")
        texto = EXEMPLOS.get(exemplo)
    if texto and texto.strip():
        consultar(texto.strip())


def pagina_experimento():
    st.title("Experimento da memória")
    dados = ler("docs/experimento_memoria_resultados.json")
    st.markdown("A ANAC mudou a regra em 2026. **O que acontece se o agente ainda lembra a antiga?**")
    afetadas = pd.DataFrame([{"condicao": CONDICOES[x["condicao"]], "nota": x["juiz"]["nota"]} for x in dados if x["id"] != "G03"])
    medias = afetadas.groupby("condicao", as_index=False)["nota"].mean()
    medias["rotulo"] = medias["nota"].map(lambda n: f"{n + 1e-9:.1f}".replace(".", ","))
    base = alt.Chart(medias).encode(y=alt.Y("condicao:N", sort=list(CONDICOES.values()), title=None, axis=alt.Axis(labelLimit=220, labelFontSize=14)))
    barras = base.mark_bar(cornerRadius=4, height=30).encode(
        x=alt.X("nota:Q", scale=alt.Scale(domain=[0, 5]), title="Nota média do juiz, de 1 a 5", axis=alt.Axis(tickCount=5)),
        color=alt.condition("datum.nota >= 4", alt.value("#0b57d0"), alt.value("#c2577f")))
    numeros = base.mark_text(align="left", dx=6, fontSize=15, fontWeight="bold", color="#1f1f1f").encode(x="nota:Q", text="rotulo:N")
    minimo = alt.Chart(pd.DataFrame({"x": [4]})).mark_rule(strokeDash=[5, 4], color="#1f1f1f").encode(x="x:Q")
    st.altair_chart((barras + numeros + minimo).properties(height=230), width="stretch")
    st.caption("Linha tracejada: mínimo para aprovar. 2 perguntas, 4 vezes cada. São poucas execuções: mostram o efeito, não uma estatística. "
               "O filtro medido é uma implementação de referência.")
    st.markdown("**O problema não era a memória. Era a autoridade dada a ela.**")

    perguntas = {g["id"]: g["pergunta"] for g in ler("dados/golden_set.json") if g["id"] in ("G01", "G02")}
    qual = st.radio("Compare as respostas gravadas", list(perguntas), format_func=perguntas.get)
    for coluna, cond in zip(st.columns(2, gap="large"), ("normal", "memoria_manda")):
        x = next(x for x in dados if x["condicao"] == cond and x["id"] == qual and x["vez"] == 1)
        with coluna, st.container(border=True):
            st.markdown(f"**{CONDICOES[cond]}** · nota {x['juiz']['nota']} de 5")
            st.write(json.loads(x["resposta"])["resposta"])


def ir(pagina: str):
    st.session_state.pagina = pagina
    if pagina == "perguntar":
        st.session_state.conversa = []


st.set_page_config(page_title="Direitos do passageiro", page_icon=":material/flight:", layout="wide")
st.html(ESTILO)
if "pessoa" not in st.session_state:
    try:
        st.session_state.pessoa = acesso.pessoa(st.context.headers)
    except acesso.SemAcesso as e:
        st.error(str(e))
        st.stop()
if minutos := int(os.getenv("PAUSA_MIN", "0")):
    st.html(PAUSA.replace("__MIN__", str(minutos)), unsafe_allow_javascript=True)
st.session_state.setdefault("conversa", [])
st.session_state.setdefault("pagina", "perguntar")
with st.sidebar:
    st.markdown("#### Direitos do passageiro")
    for chave, nome, icone in (("perguntar", "Nova pergunta", "edit_square"), ("experimento", "Experimento da memória", "science")):
        st.button(nome, icon=f":material/{icone}:", on_click=ir, args=(chave,), width="stretch",
                  type="primary" if st.session_state.pagina == chave else "secondary")
    st.caption("Projeto próprio de estudo, sem vínculo com a ANAC. Agente em Google ADK e Claude, no Cloud Run.")
if st.session_state.pagina == "perguntar":
    pagina_perguntar()
else:
    pagina_experimento()
