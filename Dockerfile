FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY agente ./agentes/agente
COPY dados ./agentes/dados
RUN useradd --create-home app
USER app
CMD ["adk", "api_server", "--host", "0.0.0.0", "--port", "8080", "--no_use_local_storage", "/app/agentes"]
