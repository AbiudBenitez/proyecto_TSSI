# SI-CAD — Sistema Inteligente de Clasificación Automática de Datos y Documentos

Sistema que clasifica automáticamente documentos en texto (registros contables, reportes técnicos, tickets de soporte, archivos administrativos) usando **NLP con embeddings multilingües + clasificador de regresión logística**, expuesto mediante una **API REST (FastAPI)** y una **plataforma web (React)**.

## Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2
- **ML**: `sentence-transformers` (paraphrase-multilingual-MiniLM-L12-v2) + scikit-learn
- **DB**: SQLite (dev) / PostgreSQL (prod)
- **Frontend**: React + Vite + TailwindCSS
- **Infra**: Docker + docker-compose

## Estructura del repositorio

```
si-cad/
├── backend/              # API FastAPI + inferencia
│   ├── app/
│   │   ├── api/v1/       # Endpoints
│   │   ├── core/         # Config, logging
│   │   ├── db/           # SQLAlchemy engine/session
│   │   ├── models/       # ORM models
│   │   ├── schemas/      # Pydantic DTOs
│   │   ├── services/     # Lógica de negocio
│   │   ├── ml/           # Encoder + clasificador (runtime)
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── ml-training/          # Pipeline offline (dataset, train, evaluate)
│   ├── data/
│   ├── src/
│   └── artifacts/
├── frontend/             # React + Vite
├── docker-compose.yml
└── README.md
```

## Quickstart (desarrollo local)

```bash
# 1. Crear venv e instalar dependencias
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Copiar variables de entorno
cp .env.example .env

# 3. Generar dataset sintético y entrenar el modelo (una sola vez)
cd ../ml-training
python -m src.generate_dataset

# 3a. Entrenamiento con SBERT (requiere red, ~500 MB de descarga)
python -m src.train --version v1.0.0

# 3b. Entrenamiento OFFLINE (TF-IDF + SVD, sin descargas)
python -m src.train_offline --version v1.0.0

# 4. Levantar la API
cd ../backend
uvicorn app.main:app --reload

# 5. Abrir docs
open http://localhost:8000/docs
```

## Despliegue con Docker

```bash
docker-compose up --build
# backend  → http://localhost:8000/docs
# frontend → http://localhost:8080
```

## Fases del proyecto

1. **Análisis** — ver `01_Analisis_y_Diseno.md`.
2. **Diseño / Arquitectura** — ver `01_Analisis_y_Diseno.md`.
3. **Desarrollo / Pruebas / Cierre** — ver `02_Desarrollo_Pruebas_Cierre.md`.
