# The recommendation service image (phase 8; decisions 0043, 0044).
# Build on a machine that has models/ (made by export_artifacts.py):  docker build -t realtime-recsys .
FROM python:3.12-slim

# LightGBM needs the OpenMP runtime, which the slim image does not include.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# uv, the same version as on the development machine.
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /bin/uv

WORKDIR /app
# UV_NO_CACHE: the download cache would otherwise stay in the image (hundreds of MB for nothing).
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    PATH="/app/.venv/bin:$PATH"

# 1) Libraries first, from uv.lock, without the dev and train groups (decision 0044).
#    This layer is rebuilt only when pyproject.toml or uv.lock change.
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-default-groups --no-install-project

# 2) The code, then the project itself (editable, so models/ is found next to the package).
COPY realtime_recsys ./realtime_recsys
RUN uv sync --frozen --no-default-groups

# 3) The model files, inside the image (decision 0043).
COPY models ./models

# Do not run as root. No chown: the service only reads /app, and a recursive chown would copy
# every file into a new layer (it doubled the image in the first build).
RUN useradd --create-home app
USER app

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)"
CMD ["uvicorn", "realtime_recsys.api:app", "--host", "0.0.0.0", "--port", "8000"]
