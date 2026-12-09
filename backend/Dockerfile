FROM python:3.13-slim
RUN pip install --no-cache-dir uv==0.11.*
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
EXPOSE 8000
# Aplica as migrações, prepara a clínica na primeira vez e sobe a API
CMD ["sh", "-c", "alembic upgrade head && python -m app.iniciar && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
