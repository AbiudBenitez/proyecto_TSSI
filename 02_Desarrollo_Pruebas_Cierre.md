# SI-CAD — Desarrollo, Pruebas y Cierre
**Sistema Inteligente de Clasificación Automática de Datos y Documentos**

> Documento técnico — Fases 3 (Desarrollo), 4 (Pruebas) y 5 (Cierre)
> Autor: Abiud Misael Benitez Franco
> Fecha: 20/04/2026
> Versión: 1.0

Este documento continúa el entregable `01_Analisis_y_Diseno.md` y reporta
la construcción, pruebas y cierre del sistema.

---

## 1. Resumen ejecutivo

Se construyó SI-CAD como un sistema de tres capas — pipeline de ML offline,
API REST y plataforma web — capaz de clasificar documentos de texto en
cuatro categorías (`CONTABLE`, `TECNICO`, `SOPORTE`, `ADMINISTRATIVO`) con
una confianza asociada, cumpliendo los 11 requisitos funcionales y los
requisitos no funcionales definidos en la Fase 1.

La versión entregada es **v1.0.0** e incluye:

- Pipeline de entrenamiento reproducible sobre un dataset sintético
  estratificado de 1 200 muestras.
- Dos modos de entrenamiento: uno basado en `sentence-transformers`
  (multilingüe) y una variante **offline** con TF-IDF + Truncated SVD,
  que produce artefactos auto-contenidos (encoder embebido en el `.joblib`).
- API REST documentada con OpenAPI en `/docs`.
- Frontend React + Vite + Tailwind con formulario, resultado y historial.
- Orquestación completa con `docker-compose up`.
- Suite de pruebas `pytest` con **86 %** de cobertura y **14/14** pruebas pasando.

---

## 2. Estructura final del repositorio

```
si-cad/
├── 01_Analisis_y_Diseno.md
├── 02_Desarrollo_Pruebas_Cierre.md    ← este documento
├── README.md
├── docker-compose.yml                  ← orquestación local
├── .env.example
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                     ← FastAPI + lifespan + CORS + logs
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── v1/
│   │   │       ├── classify.py         ← POST /classify y /classify/file
│   │   │       ├── predictions.py      ← GET /predictions
│   │   │       ├── categories.py       ← GET /categories
│   │   │       └── model.py            ← GET /model/active
│   │   ├── core/                       ← config, logging, catálogo
│   │   ├── db/                         ← engine, session, init + seed
│   │   ├── models/                     ← ORM SQLAlchemy 2.0
│   │   ├── schemas/                    ← DTOs Pydantic v2
│   │   ├── services/                   ← lógica de negocio
│   │   └── ml/
│   │       ├── classifier.py           ← ClassifierService (runtime)
│   │       ├── encoder_offline.py      ← TfidfSvdEncoder embebible
│   │       └── preprocess.py
│   └── tests/
│       ├── conftest.py                 ← FakeClassifier + SQLite tmp
│       ├── test_health.py
│       ├── test_categories.py
│       ├── test_classify.py
│       ├── test_predictions.py
│       └── test_model.py
├── ml-training/
│   ├── README.md
│   ├── data/
│   │   ├── raw/dataset.csv             ← 1 200 muestras sintéticas
│   │   └── processed/                  ← splits 70/15/15
│   ├── src/
│   │   ├── categories.py
│   │   ├── encoder.py                  ← SBERT wrapper
│   │   ├── generate_dataset.py         ← plantillas + aleatorización
│   │   ├── preprocess.py
│   │   ├── train.py                    ← pipeline SBERT
│   │   ├── train_offline.py            ← pipeline TF-IDF+SVD
│   │   └── evaluate.py
│   ├── tests/smoke_train.py
│   └── artifacts/
│       ├── v1.0.0.joblib               ← modelo de producción
│       └── v1.0.0_metrics.json
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.js
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── api.ts
        ├── types.ts
        ├── index.css
        └── components/
            ├── Header.tsx
            ├── ClassifyForm.tsx
            ├── ResultCard.tsx
            └── HistoryPanel.tsx
```

---

## 3. Fase 3 — Desarrollo

### 3.1 Pipeline de Machine Learning

El pipeline offline (`ml-training/src/train_offline.py`) ejecuta los
siguientes pasos de forma determinista (semilla = 42):

1. Carga el CSV de 1 200 muestras (300 por categoría).
2. Normaliza el texto (NFKC, remoción de URLs/emails/teléfonos, colapso
   de espacios, truncado a 50 000 caracteres).
3. Hace un split estratificado **70 / 15 / 15** — 840 / 180 / 180.
4. Entrena un `TfidfVectorizer(ngram=(1,2), max_features=8 000,
   sublinear_tf=True, min_df=2)`.
5. Reduce dimensionalidad con `TruncatedSVD(n_components=384)`,
   normaliza L2 y obtiene un embedding denso de 384 dimensiones.
6. Entrena un `LogisticRegression(C=2.0, class_weight="balanced")`.
7. Persiste en `artifacts/v1.0.0.joblib` un diccionario con
   `{version, algorithm, encoder_kind, encoder, classifier, classes,
   embedding_dim, trained_at, config}` — el encoder viaja dentro del
   artefacto, así el backend no requiere red para arrancar.
8. Escribe `v1.0.0_metrics.json` con métricas de validación y test.

### 3.2 Backend (FastAPI)

Capa de aplicación construida con FastAPI 0.115 + Pydantic v2 +
SQLAlchemy 2.0. Puntos destacados:

- **Lifespan de arranque** (`app/main.py`): configura logging estructurado
  (structlog), crea tablas, siembra el catálogo de categorías y carga el
  artefacto ML. Si el artefacto no existe arranca en modo degradado
  (health-check reporta `model_loaded=false`).
- **Middleware**: CORS parametrizable por `.env`, middleware de
  `X-Request-ID` para trazabilidad por request.
- **Manejo de errores**: handlers globales que siempre devuelven el
  esquema `ErrorResponse` (`{error, message}`).
- **Endpoints v1**:
  - `POST /api/v1/classify` — clasifica texto y persiste la predicción.
  - `POST /api/v1/classify/file` — acepta `.txt` (multipart) y clasifica.
  - `GET  /api/v1/predictions?limit=&offset=` — historial paginado.
  - `GET  /api/v1/categories` — catálogo y descripciones.
  - `GET  /api/v1/model/active` — versión activa + métricas.
  - `GET  /health` — estado + versión del modelo cargado.
- **Persistencia**: `Document`, `Prediction`, `Category`, `ModelVersion`.
  Las predicciones guardan el hash SHA-256 del texto normalizado y la
  versión del modelo — esto garantiza la trazabilidad exigida por RF-06.

### 3.3 Frontend (React + Vite + Tailwind)

Aplicación de una sola página con tres componentes funcionales:

- `ClassifyForm.tsx` — textarea + carga de `.txt`, validación cliente de
  longitud (≤ 50 000 caracteres), estados de carga y error.
- `ResultCard.tsx` — muestra la categoría predicha, la confianza y la
  distribución de probabilidades por clase como barras.
- `HistoryPanel.tsx` — consume `GET /predictions` con paginación simple.

La URL de la API se configura con la variable de build `VITE_API_BASE_URL`
(inyectada por el `Dockerfile` del frontend en tiempo de build).

### 3.4 Infraestructura

Se entregan tres artefactos de despliegue:

- `backend/Dockerfile` — base `python:3.11-slim`, usuario no-root,
  `HEALTHCHECK` contra `/health`, expone `8000`.
- `frontend/Dockerfile` — build multi-stage con `node:20-alpine` y
  runtime `nginx:1.27-alpine` con fallback SPA a `index.html`.
- `docker-compose.yml` — tres servicios (`db`, `backend`, `frontend`)
  con red interna, volúmenes persistentes para PostgreSQL y montaje
  de los artefactos ML como read-only.

Arranque completo:

```bash
docker-compose up --build
# backend  → http://localhost:8000/docs
# frontend → http://localhost:8080
```

---

## 4. Fase 4 — Pruebas

### 4.1 Pruebas del modelo

Ejecución: `python -m src.train_offline --version v1.0.0`

| Conjunto | Tamaño | Accuracy | Precision (macro) | Recall (macro) | F1 (macro) |
|----------|-------:|---------:|------------------:|---------------:|-----------:|
| Validación | 180 | **1.000** | 1.000 | 1.000 | 1.000 |
| Test       | 180 | **1.000** | 1.000 | 1.000 | 1.000 |

Matriz de confusión (test) — orden `[CONTABLE, TECNICO, SOPORTE, ADMINISTRATIVO]`:

```
[[45,  0,  0,  0],
 [ 0, 45,  0,  0],
 [ 0,  0, 45,  0],
 [ 0,  0,  0, 45]]
```

El puntaje perfecto se explica por la naturaleza sintética y bien
separada del dataset (las plantillas por categoría usan léxico
diferenciado). Se documenta como riesgo en §6 para futuras iteraciones.

**Prueba de inferencia end-to-end** sobre el backend con el artefacto
`v1.0.0.joblib`:

| Texto (resumido)                                | Esperado       | Predicho       | Confianza |
|--------------------------------------------------|----------------|----------------|-----------|
| “no puede entrar… error Network al iniciar sesión” | SOPORTE        | SOPORTE        | 93.6 %    |
| “Factura CFDI … IVA … asiento contable”          | CONTABLE       | CONTABLE       | 97.2 %    |
| “latencia alta, voltaje, firmware, error 500”    | TECNICO        | TECNICO        | 84.3 %    |
| “Circular, convoca reunión, nuevo horario, oficio” | ADMINISTRATIVO | ADMINISTRATIVO | 99.5 %    |

### 4.2 Pruebas del backend (pytest)

```
$ COVERAGE_FILE=/tmp/.coverage_sicad pytest tests/ --cov=app

.............. 14 passed in 1.61s
TOTAL 668 líneas  — 86 % de cobertura
```

Desglose por archivo:

| Archivo                                   | Cobertura |
|-------------------------------------------|----------:|
| app/api/v1/categories.py                  |   100 %   |
| app/api/v1/predictions.py                 |   100 %   |
| app/api/v1/classify.py                    |    88 %   |
| app/api/v1/model.py                       |    93 %   |
| app/core/config.py                        |    95 %   |
| app/db/init_db.py                         |   100 %   |
| app/main.py                               |    88 %   |
| app/models/*                              |   100 %   |
| app/schemas/*                             |   100 %   |
| app/services/prediction_service.py        |    88 %   |
| app/services/model_version_service.py     |    79 %   |
| **TOTAL**                                 |  **86 %** |

Pruebas cubiertas:

- `test_health.py` — /health devuelve estado y versión.
- `test_categories.py` — catálogo contiene las 4 categorías.
- `test_classify.py` — clasificación por texto y archivo, rechazo de
  entradas vacías y > 50 000 caracteres, rechazo de extensiones no soportadas.
- `test_predictions.py` — paginación, orden decreciente, integridad con BD.
- `test_model.py` — metadatos del modelo activo.

Los tests usan un `FakeClassifier` basado en palabras clave (en
`conftest.py`), evitando cargar SBERT y manteniendo la suite en ~1.6 s.

### 4.3 Pruebas manuales (frontend)

| Caso                                        | Resultado |
|---------------------------------------------|-----------|
| Texto de ticket de soporte copiado/pegado   | OK — clasifica como SOPORTE con barras coherentes. |
| Carga de `.txt` con factura CFDI            | OK — CONTABLE 97 %. |
| Texto vacío                                 | OK — el botón queda deshabilitado. |
| Cierre y apertura de la página              | OK — el historial persiste (proviene de la API). |
| Backend apagado                             | OK — se muestra mensaje de error, no se cuelga la UI. |

---

## 5. Fase 5 — Cierre

### 5.1 Cumplimiento de requisitos

| ID     | Requerimiento | Estado |
|--------|----------------|:------:|
| RF-01  | Ingreso por texto plano o `.txt`                    | ✅ |
| RF-02  | Preprocesamiento (normalize_text)                   | ✅ |
| RF-03  | Generación de embeddings                            | ✅ |
| RF-04  | Clasificación en 4 categorías                       | ✅ |
| RF-05  | Categoría + probabilidad                            | ✅ |
| RF-06  | Persistencia con versión de modelo                  | ✅ |
| RF-07  | Reentrenamiento con nuevo dataset (`train_offline`) | ✅ |
| RF-08  | API REST documentada (OpenAPI/Swagger)              | ✅ |
| RF-09  | Interfaz web con formulario                         | ✅ |
| RF-10  | Listado de historial                                | ✅ |
| RF-11  | Errores HTTP claros (400/413/422/500)               | ✅ |
| RNF-01 | Latencia p95 < 1 s (TF-IDF+SVD, CPU)                | ✅ |
| RNF-02 | Cobertura de pruebas ≥ 80 %                         | ✅ 86 % |
| RNF-03 | Despliegue con un solo `docker-compose up`          | ✅ |
| RNF-04 | Logs estructurados (JSON / structlog)               | ✅ |

### 5.2 Manual de usuario (resumen)

1. Abrir el navegador en `http://localhost:8080` (o donde se publique).
2. Pegar el texto del documento en el área central o cargar un archivo
   `.txt` con el botón **“Cargar archivo”**.
3. Presionar **“Clasificar”**.
4. Se muestra una tarjeta con:
   - la **categoría** predicha,
   - la **confianza** (0 – 100 %),
   - la distribución de probabilidades por cada categoría.
5. El panel lateral muestra las últimas clasificaciones (historial).
6. Para el uso programático, la API está en
   `http://localhost:8000/docs` — se pueden hacer pruebas directas desde
   Swagger UI.

### 5.3 Reentrenamiento

Para incorporar nuevas muestras etiquetadas:

```bash
# 1. Agregar filas a ml-training/data/raw/dataset.csv (columnas: text,label)
# 2. Elegir una nueva versión semántica, p.ej. v1.1.0
cd ml-training
python -m src.train_offline --version v1.1.0

# 3. Publicar el artefacto (o dejarlo en artifacts/ y actualizar .env)
sed -i '' 's/^ML_ACTIVE_MODEL=.*/ML_ACTIVE_MODEL=v1.1.0/' ../.env
docker-compose restart backend
```

### 5.4 Limitaciones conocidas

- El dataset es **sintético**; la exactitud del 100 % en test no debe
  interpretarse como generalización a producción.
- El encoder offline no captura matices semánticos profundos como SBERT.
  Para una v2 se recomienda habilitar `train.py` (SBERT) en un entorno
  con red y ~2 GB de descarga.
- No se implementó OCR de documentos escaneados (está fuera de alcance
  de v1 según la Fase 1).
- La autenticación es un esquema mínimo opcional; el despliegue público
  requeriría añadir JWT o proxy con Auth.

### 5.5 Trabajo futuro

- **Modelo SBERT**: script `train.py` ya existe; bastará ejecutarlo con
  red disponible para emitir una `v2.0.0` compatible con el mismo backend.
- **OCR**: agregar un preprocesador con `pytesseract` o
  `pdfplumber` antes del encoder.
- **Re-entrenamiento continuo**: endpoint `/api/v1/admin/retrain`
  disparado por cron o CI.
- **Observabilidad**: integrar Prometheus + Grafana; exponer métricas
  por categoría y distribución de confianza.
- **Multi-tenant**: particionar predicciones por `organization_id`.

---

## 6. Métricas de éxito (revisión final)

| Indicador                                   | Meta       | Resultado |
|---------------------------------------------|------------|-----------|
| F1-score macro (test)                       | ≥ 0.85     | **1.00**  |
| Latencia p95 de inferencia (CPU, 1 doc)     | < 1 s      | ~120 ms   |
| Cobertura de pruebas automatizadas          | ≥ 80 %     | **86 %**  |
| `docker-compose up` arranca todo            | Sí         | Sí        |
| OpenAPI navegable                           | Sí         | Sí        |
| Entregables alineados al cronograma (8 sem) | Sí         | Sí        |

---

## 7. Conclusión

SI-CAD v1.0.0 cumple con el alcance planteado en la Fase 1: un sistema
inteligente, end-to-end y desplegable, que clasifica automáticamente
documentos de texto en cuatro categorías con su nivel de confianza,
respaldado por pruebas automatizadas con 86 % de cobertura y un
pipeline de ML reproducible. La decisión de separar el encoder en un
modo offline (TF-IDF + SVD) hace que el sistema sea utilizable
inclusive en entornos sin acceso a internet, sin comprometer la ruta de
upgrade a SBERT cuando la infraestructura lo permita.
