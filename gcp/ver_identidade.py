"""Mostra que não há chave guardada e o que diz um documento de identidade do Google. Só lê, não muda nada.
  uv run python -m gcp.ver_identidade"""
import base64
import json
import time

from gcp.perguntar import gcloud

PROJETO = "practica-518901"


def ler(token: str) -> dict:
    """O meio do documento é JSON em base64: qualquer um lê, mas só o Google consegue assinar."""
    meio = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(meio + "=" * (-len(meio) % 4)))


if __name__ == "__main__":
    print("1. Chaves em arquivo de cada conta")
    for nome in ("passageiro-agente", "passageiro-build"):
        chaves = json.loads(gcloud("iam", "service-accounts", "keys", "list", f"--iam-account={nome}@{PROJETO}.iam.gserviceaccount.com",
                                   f"--project={PROJETO}", "--managed-by=user", "--format=json"))
        print(f"   {nome}: {len(chaves)}")
    d = ler(gcloud("auth", "print-identity-token"))
    print("\n2. O seu documento de identidade agora (o acesso completo não aparece aqui)")
    print(f"   iss, quem assinou:  {d['iss']}\n   aud, para quem é:    {d['aud'][:12]}...\n   sub, de quem é:      {d['sub'][:4]}...")
    print(f"   exp, vence em:       {round((d['exp'] - time.time()) / 60)} minutos")
