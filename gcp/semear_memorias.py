"""Copia dados/memorias.json para o Firestore. Repetir não duplica.
Uso: GOOGLE_CLOUD_PROJECT=ID uv run python -m gcp.semear_memorias"""
from agente import banco


def documentos() -> dict[str, dict]:
    return {f"{m['tema']}-{m['data']}": m for m in banco.ler_arquivo("memorias")}


if __name__ == "__main__":
    docs = documentos()
    for nome, dados in docs.items():
        banco.cliente().collection("memorias").document(nome).set(dados)
    print(len(docs), "memórias no Firestore")
