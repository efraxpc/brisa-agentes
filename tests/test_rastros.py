"""CAPA 1 dos rastros: cada nó aparece com a sua duração e o texto da pessoa fica fora."""
import json

import pytest
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from test_grafo import BOM, CAMINHO_OK, correr, intencao


@pytest.fixture(scope="module")
def memoria_de_rastros():
    saida = InMemorySpanExporter()
    if not isinstance(trace.get_tracer_provider(), TracerProvider):
        trace.set_tracer_provider(TracerProvider())
    trace.get_tracer_provider().add_span_processor(SimpleSpanProcessor(saida))
    return saida


def rastros(saida, monkeypatch, texto):
    monkeypatch.setenv("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", texto)
    saida.clear()
    correr(monkeypatch, intencao(), BOM)
    return saida.get_finished_spans()


def test_cada_no_tem_o_seu_rastro(memoria_de_rastros, monkeypatch):
    nomes = " ".join(s.name for s in rastros(memoria_de_rastros, monkeypatch, "NO_CONTENT"))
    assert [n for n in CAMINHO_OK if n not in nomes] == []


def test_o_texto_da_pessoa_fica_fora(memoria_de_rastros, monkeypatch):
    def tudo(texto):
        return " ".join(json.dumps(dict(s.attributes), ensure_ascii=False, default=str) for s in rastros(memoria_de_rastros, monkeypatch, texto))
    assert "Meu voo atrasou" in tudo("SPAN_ONLY"), "sem isto a prova não provaria nada"
    assert "Meu voo atrasou" not in tudo("NO_CONTENT") and "Art. 27: ainda" not in tudo("NO_CONTENT")


def test_o_pacote_que_envia_esta_instalado():
    """Sem ele o ADK só avisa no log e não envia nada."""
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    assert OTLPSpanExporter
