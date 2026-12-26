"""Pergunta ao agente publicado no Cloud Run, com a sua conta do gcloud.
  python3 gcp/perguntar.py "Meu voo atrasou 3 horas. Tenho direito a comida?"
  python3 gcp/perguntar.py            (modo conversa; Enter vazio sai)"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request


def gcloud(*args: str) -> str:
    r = subprocess.run(["gcloud", *args], capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        sys.exit(f"gcloud falhou: {r.stderr.strip()[:300] or 'sem resposta'}")
    return r.stdout.strip()


def post(url: str, token: str, dados: dict):
    pedido = urllib.request.Request(url, data=json.dumps(dados).encode(),
                                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=180) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"O agente respondeu HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")


def perguntar(url: str, token: str, pergunta: str):
    inicio = time.time()
    sessao = post(f"{url}/apps/agente/users/teste/sessions", token, {})["id"]
    eventos = post(f"{url}/run", token, {"app_name": "agente", "user_id": "teste", "session_id": sessao,
                                         "new_message": {"role": "user", "parts": [{"text": pergunta}]}})
    textos = [p["text"] for e in eventos for p in (e.get("content") or {}).get("parts", []) if p.get("text")]
    r = json.loads(textos[-1])
    print(f"\n{r['resposta']}\n")
    print(f"  status: {r['status']} | tema: {r['tema'] or '-'} | artigos: {', '.join(r['artigos']) or '-'}")
    print(f"  já é devido agora: {', '.join(r['direitos']) or 'nada'}")
    if r["falta_saber"]:
        print(f"  falta saber: {r['falta_saber']}")
    print(f"  {time.time() - inicio:.1f} s | {r['aviso']}\n")


if __name__ == "__main__":
    url = gcloud("run", "services", "describe", "passageiro-agente", "--region", "southamerica-east1", "--format=value(status.url)")
    token = gcloud("auth", "print-identity-token")
    if len(sys.argv) > 1:
        perguntar(url, token, " ".join(sys.argv[1:]))
    else:
        while pergunta := input("Pergunta: ").strip():
            perguntar(url, token, pergunta)
