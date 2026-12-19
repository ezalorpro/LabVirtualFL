FROM python:3.12.16-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_CACHE_DIR=/tmp/uv-cache

RUN pip install --no-cache-dir uv==0.13.15 \
    && groupadd --gid 1000 appuser \
    && useradd --uid 1000 --gid 1000 --create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /app /data/artifacts \
    && chown -R appuser:appuser /app /data

WORKDIR /app

COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN uv sync --frozen --no-install-project --group dev \
    && chmod -R a+rX /opt/venv \
    && rm -rf /tmp/uv-cache

COPY LICENSE NOTICE /usr/share/licenses/labvirtual/
COPY --chown=appuser:appuser LICENSE NOTICE ./
COPY --chown=appuser:appuser backend/src ./src
COPY --chown=appuser:appuser backend/tests ./tests

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app/src"

USER appuser

EXPOSE 18080

CMD ["python", "-m", "labvirtual.api"]
