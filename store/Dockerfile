# The demo store (decision 0058). Only the store dependency group: no models, no
# LightGBM, no api code. Built from the repository root:
#   docker build -f store/Dockerfile .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_CACHE=1 PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --only-group store --no-install-project

COPY store ./store

RUN useradd --create-home app
USER app

EXPOSE 8501
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/store/_stcore/health')"

# Served under /store behind Caddy (decision 0058).
CMD ["streamlit", "run", "store/app.py", \
     "--server.port", "8501", "--server.address", "0.0.0.0", "--server.headless", "true", \
     "--server.baseUrlPath", "store", "--browser.gatherUsageStats", "false"]
