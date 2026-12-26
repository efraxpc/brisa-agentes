"""De onde sai a memória: arquivo do PC (padrão) ou Firestore, com MEMORIA=firestore."""
import json
import os
from functools import cache
from pathlib import Path

DADOS = Path(__file__).resolve().parent.parent / "dados"


@cache
def cliente():
    from google.cloud import firestore
    return firestore.Client(project=os.environ["GOOGLE_CLOUD_PROJECT"])


def ler_arquivo(nome: str):
    return json.loads((DADOS / f"{nome}.json").read_text(encoding="utf-8"))


def buscar_regra(tema: str) -> dict | None:
    """A fonte oficial sempre sai do arquivo versionado, nunca da memória."""
    return next((r for r in ler_arquivo("regras") if r["tema"] == tema), None)


def ler_memorias() -> list[dict]:
    if os.getenv("MEMORIA", "arquivo") == "firestore":
        return [d.to_dict() for d in cliente().collection("memorias").stream()]
    return ler_arquivo("memorias")
