# ──────────────────────────────────────────────────────────────
# SI-CAD · Backend (FastAPI + scikit-learn + sentence-transformers)
# Imagen de producción mínima, basada en python:3.11-slim.
# ──────────────────────────────────────────────────────────────
FROM python:3.11-slim AS base

# Evitar .pyc en disco y bufferizar stdout para logs limpios.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Dependencias del sistema necesarias para compilar algunos paquetes
# científicos (numpy/scikit-learn) y para psycopg.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 1. Instalar dependencias primero → mejor cache de Docker.
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --upgrade pip \
    && pip install -r /app/requirements.txt

# 2. Copiar el código del backend.
COPY backend/app /app/app
COPY backend/pytest.ini /app/pytest.ini

# 3. Los artefactos del modelo se montan en runtime vía volumen
#    (ver docker-compose.yml). En build los creamos vacíos para
#    que el path exista aunque aún no haya modelo.
RUN mkdir -p /ml-training/artifacts

# Usuario no-root por seguridad.
RUN useradd --create-home --shell /bin/bash sicad \
    && chown -R sicad:sicad /app /ml-training
USER sicad

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
