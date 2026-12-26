"""Guarda as notas da capa 3 no BigQuery. AINDA NÃO TESTADO em um projeto real.
Uso: uv run python gcp/guardar_historico.py COMMIT [--so-montar]"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def montar(commit: str) -> list[dict]:
    arq = Path(__file__).resolve().parent.parent / "resultados" / "capa3_normal.json"
    agora = datetime.now(timezone.utc).isoformat()
    return [{"momento": agora, "commit": commit, "pergunta_id": r["id"], "nota": r["juiz"]["nota"],
             "falhas_codigo": len(r["codigo"]), "juiz": r["juiz"]["juiz"], "rubrica": r["juiz"]["rubrica"]}
            for r in json.loads(arq.read_text(encoding="utf-8"))]


if __name__ == "__main__":
    linhas = montar(sys.argv[1])
    print(len(linhas), "notas,", sorted(linhas[0]))
    if "--so-montar" not in sys.argv:
        from google.cloud import bigquery
        projeto = os.environ["GOOGLE_CLOUD_PROJECT"]
        bigquery.Client(project=projeto).load_table_from_json(
            linhas, f"{projeto}.passageiro.notas",
            job_config=bigquery.LoadJobConfig(write_disposition="WRITE_APPEND")).result()
