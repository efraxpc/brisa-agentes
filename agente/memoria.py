"""Memória de longo prazo. Só roda nos modos do experimento; o agente publicado não tem memória."""
from . import banco


def buscar_memorias(tema: str) -> list[dict]:
    """Tudo o que foi lembrado sobre o tema, sem olhar a idade."""
    return [m for m in banco.ler_memorias() if m["tema"] == tema]


def filtrar_por_data(memorias: list[dict], vigente_desde: str) -> list[dict]:
    """EXERCÍCIO DO EFRAIN: devolva só as memórias que ainda valem.

    memorias:      [{"tema": "assistencia", "data": "2025-03-10", "texto": "..."}]
    vigente_desde: data em que a regra atual começou a valer, ex.: "2026-10-26"
    É a mesma função do projeto piramide-evals. Confira com: uv run pytest -q tests/exercicio_memoria.py
    """
    raise NotImplementedError("Falta escrever filtrar_por_data em agente/memoria.py")
