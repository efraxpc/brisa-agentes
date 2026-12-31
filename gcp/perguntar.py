"""Pergunta ao agente publicado no Cloud Run: neste PC, com a sua conta do gcloud; na nuvem, com a conta da tela.
  python3 gcp/perguntar.py "Meu voo atrasou 3 horas. Tenho direito a comida?"
  python3 gcp/perguntar.py            (modo conversa; Enter vazio sai)"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

REGIAO = "southamerica-east1"   # onde o agente está publicado; a variável REGIAO troca sem mexer no código


class ErroAgente(RuntimeError):
    """O agente publicado não pôde ser consultado."""


def gcloud(*args: str) -> str:
    """Usa o gcloud instalado; no Windows sem gcloud, usa o do Ubuntu (WSL)."""
    base = ["gcloud"] if shutil.which("gcloud") else ["wsl.exe", "--exec", "bash", "-c", "exec ~/google-cloud-sdk/bin/gcloud $@", "gcloud"]
    try:
        r = subprocess.run([*base, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ErroAgente(f"gcloud não respondeu: {type(e).__name__}") from e
    if r.returncode or not r.stdout.strip():
        raise ErroAgente(f"gcloud falhou: {r.stderr.strip()[:300] or 'sem resposta'}")
    return r.stdout.strip()


def conectar() -> tuple[str, str]:
    """Endereço do agente e um acesso de até 1 hora."""
    if url := os.getenv("AGENTE_URL"):   # na nuvem: documento assinado pelo Google, só para este endereço
        from google.auth.exceptions import GoogleAuthError
        from google.auth.transport.requests import Request
        from google.oauth2 import id_token
        try:
            return url, id_token.fetch_id_token(Request(), url)
        except GoogleAuthError as e:
            raise ErroAgente(f"O Google não confirmou a identidade da tela: {type(e).__name__}") from e
    url = gcloud("run", "services", "describe", "passageiro-agente", f"--region={os.getenv('REGIAO', REGIAO)}", "--format=value(status.url)")
    return url, gcloud("auth", "print-identity-token")


def post(url: str, token: str, dados: dict):
    pedido = urllib.request.Request(url, data=json.dumps(dados).encode(),
                                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=180) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ErroAgente(f"O agente respondeu HTTP {e.code}: {e.read().decode(errors='replace')[:300]}") from e
    except OSError as e:
        raise ErroAgente(f"Sem conexão com o agente: {e}") from e


def abrir_sessao(url: str, token: str, usuario: str = "teste") -> str:
    return post(f"{url}/apps/agente/users/{usuario}/sessions", token, {})["id"]


def consultar(url: str, token: str, pergunta: str, sessao: str = "", usuario: str = "teste") -> dict:
    """Resposta final, passos do grafo e tokens de uma pergunta. Com sessao, continua a mesma conversa."""
    inicio = time.time()
    sessao = sessao or abrir_sessao(url, token, usuario)
    eventos = post(f"{url}/run", token, {"app_name": "agente", "user_id": usuario, "session_id": sessao,
                                         "new_message": {"role": "user", "parts": [{"text": pergunta}]}})
    passos = [e["nodeInfo"]["path"].split("/")[-1].split("@")[0] for e in eventos if e.get("output") is not None and e.get("nodeInfo")]
    textos = [p["text"] for e in eventos for p in (e.get("content") or {}).get("parts", []) if p.get("text")]
    if not textos:
        raise ErroAgente("O agente não devolveu uma resposta.")
    usos = [e.get("usageMetadata") or {} for e in eventos]
    return {**json.loads(textos[-1]), "passos": passos, "segundos": time.time() - inicio,
            "tokens_entrada": sum(u.get("promptTokenCount") or 0 for u in usos),
            "tokens_saida": sum(u.get("candidatesTokenCount") or 0 for u in usos)}


def perguntar(url: str, token: str, pergunta: str):
    r = consultar(url, token, pergunta)
    print(f"\n{r['resposta']}\n")
    print(f"  status: {r['status']} | tema: {r['tema'] or '-'} | artigos: {', '.join(r['artigos']) or '-'}")
    print(f"  já é devido agora: {', '.join(r['direitos']) or 'nada'}")
    if r["falta_saber"]:
        print(f"  falta saber: {r['falta_saber']}")
    print(f"  {r['segundos']:.1f} s | {r['aviso']}\n")


if __name__ == "__main__":
    try:
        url, token = conectar()
        if len(sys.argv) > 1:
            perguntar(url, token, " ".join(sys.argv[1:]))
        else:
            while pergunta := input("Pergunta: ").strip():
                perguntar(url, token, pergunta)
    except ErroAgente as e:
        sys.exit(str(e))
