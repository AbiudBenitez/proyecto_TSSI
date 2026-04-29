# SI-CAD — Análisis y Diseño del Sistema
**Sistema Inteligente de Clasificación Automática de Datos y Documentos**

> Documento técnico — Fase 1 (Análisis) y Fase 2 (Diseño / Arquitectura)
> Autor: Abiud Misael Benitez Franco
> Fecha: 20/04/2026
> Versión: 1.0

---

## 1. Objetivo del sistema

Desarrollar un sistema inteligente capaz de interpretar, analizar y clasificar automáticamente información textual (registros contables, reportes técnicos, tickets de soporte y archivos administrativos) sin depender de reglas fijas, utilizando técnicas de Procesamiento de Lenguaje Natural (NLP) y aprendizaje automático. El sistema retornará la categoría predicha junto con un nivel de confianza asociado.

El producto final será una **API REST inteligente** acompañada de una **plataforma web funcional** donde el usuario puede ingresar un documento en texto y recibir su clasificación inmediata.

---

## 2. Alcance

### Dentro del alcance
- Clasificación semántica de texto en 4 categorías iniciales.
- API REST documentada (OpenAPI/Swagger).
- Interfaz web para uso por usuario final.
- Persistencia de predicciones y trazabilidad por versión de modelo.
- Pipeline de entrenamiento reproducible con dataset versionado.
- Métricas de evaluación (accuracy, precision, recall, F1).

### Fuera del alcance (v1)
- OCR de documentos escaneados (se asume texto ya extraído).
- Autenticación y multi-tenancy avanzados (sólo un esquema básico opcional).
- Re-entrenamiento automático en línea.

---

## 3. Requerimientos funcionales

| ID | Requerimiento |
|----|---------------|
| RF-01 | El sistema debe aceptar texto plano por copia o carga de archivo (`.txt`). |
| RF-02 | El sistema debe preprocesar el texto (limpieza, normalización, eliminación de stopwords, lowercase). |
| RF-03 | El sistema debe generar embeddings semánticos del texto usando un modelo multilingüe. |
| RF-04 | El sistema debe clasificar el documento en una de las categorías: CONTABLE, TECNICO, SOPORTE, ADMINISTRATIVO. |
| RF-05 | El sistema debe devolver la categoría predicha y la probabilidad asociada (confianza). |
| RF-06 | El sistema debe almacenar cada predicción junto con la versión del modelo utilizada. |
| RF-07 | El sistema debe permitir reentrenar el modelo con nuevas muestras etiquetadas. |
| RF-08 | El sistema debe exponer la funcionalidad vía API REST documentada con OpenAPI. |
| RF-09 | El sistema debe ofrecer una interfaz web con formulario de ingreso de texto y visualización del resultado. |
| RF-10 | El sistema debe listar el historial de clasificaciones realizadas. |
| RF-11 | El sistema debe manejar errores con respuestas HTTP claras (400, 413, 422, 500). |

---

## 4. Requerimientos no funcionales

| ID | Requerimiento |
|----|---------------|
| RNF-01 | **Rendimiento**: inferencia en < 1 s por documento en CPU moderna. |
| RNF-02 | **Escalabilidad**: arquitectura contenerizada, escalable horizontalmente detrás de un balanceador. |
| RNF-03 | **Precisión**: F1-score objetivo ≥ 0.85 en el conjunto de prueba. |
| RNF-04 | **Mantenibilidad**: código modular, tipado, cubierto por tests, siguiendo PEP 8 y principios SOLID. |
| RNF-05 | **Portabilidad**: ejecutable con Docker en Linux/macOS/Windows. |
| RNF-06 | **Seguridad**: validación de entrada (longitud máxima, content-type), CORS restringido, rate-limiting básico. |
| RNF-07 | **Observabilidad**: logging estructurado (JSON), métricas de modelo y request-id por petición. |
| RNF-08 | **Documentación**: OpenAPI auto-generado + README técnico + diagramas de arquitectura. |
| RNF-09 | **Reproducibilidad**: `requirements.txt` fijado, seeds de entrenamiento fijadas, modelo versionado. |

---

## 5. Categorías y dataset

### Categorías objetivo (multi-clase)
1. **CONTABLE** — facturas, balances, asientos contables, estados financieros.
2. **TECNICO** — reportes técnicos, manuales, especificaciones, informes de ingeniería.
3. **SOPORTE** — tickets de soporte, incidencias, quejas de usuarios, solicitudes de ayuda.
4. **ADMINISTRATIVO** — oficios, memorandos, circulares, comunicaciones internas.

### Estrategia de dataset
- Dataset sintético inicial generado por prompts + ejemplos reales anonimizados.
- Formato: CSV con columnas `text`, `label`.
- División: 70% entrenamiento, 15% validación, 15% prueba (estratificado).
- Objetivo: ≥ 250 muestras por clase para v1.

---

## 6. Entidades principales (modelo de datos)

```
Document
  - id (UUID, PK)
  - text (TEXT)
  - text_hash (VARCHAR, idx)         # para deduplicación
  - source (VARCHAR)                 # "api", "web", "file"
  - created_at (TIMESTAMP)

Category
  - id (INTEGER, PK)
  - code (VARCHAR, UNIQUE)           # "CONTABLE", "TECNICO", ...
  - name (VARCHAR)
  - description (TEXT)

Prediction
  - id (UUID, PK)
  - document_id (FK → Document)
  - category_id (FK → Category)
  - confidence (FLOAT)               # 0..1
  - model_version_id (FK → ModelVersion)
  - probabilities_json (JSON)        # probabilidad por cada clase
  - created_at (TIMESTAMP)

ModelVersion
  - id (UUID, PK)
  - version (VARCHAR, UNIQUE)        # "v1.0.0"
  - algorithm (VARCHAR)              # "MiniLM + LogReg"
  - metrics_json (JSON)              # accuracy, precision, recall, f1
  - artifact_path (VARCHAR)          # ruta al .pkl
  - trained_at (TIMESTAMP)
  - is_active (BOOLEAN)

DatasetSample
  - id (UUID, PK)
  - text (TEXT)
  - category_id (FK → Category)
  - split (VARCHAR)                  # "train", "val", "test"
  - source (VARCHAR)
  - created_at (TIMESTAMP)
```

### Diagrama ER (simplificado)

```
Category 1──* Prediction *──1 Document
                   │
                   *
                   │
                   1
             ModelVersion

Category 1──* DatasetSample
```

---

## 7. Casos de uso principales

### CU-01 Clasificar documento (síncrono)
- **Actor**: Usuario final / sistema cliente.
- **Precondición**: modelo activo cargado.
- **Flujo principal**:
  1. El usuario envía `POST /api/v1/classify` con `{ "text": "..." }`.
  2. El sistema valida el payload (longitud, no vacío).
  3. El sistema preprocesa y vectoriza el texto.
  4. El clasificador predice la categoría y retorna probabilidades.
  5. Se persiste `Document` + `Prediction`.
  6. Se responde `{ category, confidence, probabilities, prediction_id }`.
- **Flujos alternativos**: texto vacío → 422; texto > 50k chars → 413.

### CU-02 Consultar historial
- **Actor**: Usuario final.
- **Flujo**: `GET /api/v1/predictions?limit=50&offset=0` → lista paginada.

### CU-03 Cargar archivo de texto
- **Actor**: Usuario final.
- **Flujo**: `POST /api/v1/classify/file` con `multipart/form-data` → idéntico a CU-01.

### CU-04 Entrenar modelo
- **Actor**: Administrador / pipeline CI.
- **Flujo**: script CLI `python -m ml_training.train --dataset data/dataset.csv` → genera `ModelVersion` y artefactos.

### CU-05 Evaluar modelo
- **Actor**: Administrador.
- **Flujo**: `python -m ml_training.evaluate --model-version v1.0.0` → reporte de métricas.

---

## 8. Arquitectura del sistema

### 8.1 Estilo arquitectónico
Arquitectura en **capas** con separación clara entre API, dominio, servicios y capa de ML, empaquetada en contenedores. Esta elección se justifica en:

- **Bajo acoplamiento**: el modelo ML se puede reemplazar sin tocar la API.
- **Testabilidad**: cada capa es unidad pytest-testable por separado.
- **Escalabilidad**: el servicio FastAPI es stateless y horizontalmente escalable.

### 8.2 Componentes

```
┌───────────────────────────────────────────────────────────────┐
│                      Frontend (React + Vite)                  │
│   Formulario de texto  |  Resultado  |  Historial             │
└───────────────────────────────────────────────────────────────┘
                            │  HTTPS / JSON
                            ▼
┌───────────────────────────────────────────────────────────────┐
│                   Backend API (FastAPI)                       │
│   • routes/         endpoints REST                            │
│   • services/       orquestación (Document, Prediction)       │
│   • ml/             encoder + clasificador (singleton)        │
│   • db/             SQLAlchemy repositorios                   │
│   • schemas/        Pydantic (request/response)               │
└───────────────────────────────────────────────────────────────┘
            │                         │
            ▼                         ▼
   ┌────────────────┐         ┌──────────────────┐
   │   PostgreSQL   │         │ Modelo .pkl + SBERT │
   │  (SQLite dev)  │         │   (artifact store)   │
   └────────────────┘         └──────────────────┘
```

### 8.3 Pipeline de ML (offline)

```
CSV dataset ──► Preprocess ──► Embeddings (SBERT) ──► Train LogReg ──► Evaluate
                                                         │
                                                         ▼
                                                   model_v1.0.0.pkl
                                                   metrics.json
```

### 8.4 Pipeline de inferencia (online)

```
HTTP Request ─► Validate ─► Preprocess ─► Encode (SBERT) ─► Predict ─► Persist ─► Response
```

---

## 9. Stack tecnológico y justificación

| Capa | Tecnología | Justificación |
|------|------------|---------------|
| Lenguaje backend | Python 3.11 | Ecosistema ML maduro (sklearn, PyTorch, HF). |
| Framework API | FastAPI | Async, Pydantic, OpenAPI automático, tipado. |
| ML embeddings | sentence-transformers `paraphrase-multilingual-MiniLM-L12-v2` | Multilingüe (español), ligero (~120MB), CPU-friendly. |
| Clasificador | scikit-learn `LogisticRegression` | Rápido, interpretable, suficiente sobre embeddings de alta calidad. |
| ORM | SQLAlchemy 2.0 | Estándar producción. |
| DB dev | SQLite | Zero-config, suficiente para pruebas. |
| DB prod | PostgreSQL 16 | Production-ready, soporte JSON, transaccional. |
| Frontend | React + Vite + Tailwind | Moderno, DX rápido, bundle pequeño. |
| Tests | pytest + httpx + pytest-cov | Estándar de la industria. |
| Contenedores | Docker + docker-compose | Reproducibilidad. |
| CI | GitHub Actions (opcional) | Lint + tests automáticos. |

---

## 10. Contrato de la API (v1)

### `POST /api/v1/classify`
**Request**:
```json
{ "text": "Factura n.º 123 del cliente ACME por $1,234.56..." }
```

**Response 200**:
```json
{
  "prediction_id": "8f1c...",
  "category": "CONTABLE",
  "confidence": 0.94,
  "probabilities": {
    "CONTABLE": 0.94,
    "TECNICO": 0.02,
    "SOPORTE": 0.01,
    "ADMINISTRATIVO": 0.03
  },
  "model_version": "v1.0.0",
  "processed_at": "2026-04-20T18:05:11Z"
}
```

### `POST /api/v1/classify/file`
Multipart con campo `file` (`.txt`, `.md`). Mismo schema de respuesta.

### `GET /api/v1/predictions?limit=&offset=`
Lista paginada de predicciones.

### `GET /api/v1/categories`
Lista el catálogo de categorías.

### `GET /api/v1/model/active`
Información del modelo actualmente en producción.

### `GET /health`
Health-check (liveness + model loaded).

---

## 11. Fases del proyecto

| Fase | Objetivo | Entregable clave |
|------|----------|------------------|
| **1. Análisis** | Extraer requerimientos y alcance. | Este documento. |
| **2. Diseño** | Modelo de datos, API, flujos, arquitectura. | Este documento + diagramas. |
| **3. Arquitectura** | Estructura del repo, infraestructura, CI. | Skeleton de proyecto + Docker. |
| **4. Desarrollo** | Backend, ML, Frontend, Tests. | Sistema funcional end-to-end. |
| **5. Pruebas** | Unitarias, integración, métricas del modelo. | Reporte de calidad + cobertura. |
| **6. Cierre** | Documentación final y demo. | README + presentación + video demo. |

---

## 12. Estructura del repositorio propuesta

```
si-cad/
├── backend/
│   ├── app/
│   │   ├── api/v1/              # Routers FastAPI
│   │   ├── core/                # Config, logging, settings
│   │   ├── db/                  # Engine, session, base
│   │   ├── models/              # SQLAlchemy ORM
│   │   ├── schemas/             # Pydantic
│   │   ├── services/            # Lógica de negocio
│   │   ├── ml/                  # Encoder + clasificador
│   │   └── main.py
│   ├── tests/
│   ├── alembic/                 # Migraciones
│   ├── Dockerfile
│   └── requirements.txt
├── ml-training/
│   ├── data/
│   │   ├── raw/
│   │   └── processed/
│   ├── notebooks/
│   ├── src/
│   │   ├── preprocess.py
│   │   ├── train.py
│   │   └── evaluate.py
│   └── artifacts/               # modelos entrenados
├── frontend/
│   ├── src/
│   ├── public/
│   ├── index.html
│   └── package.json
├── docker-compose.yml
├── .github/workflows/ci.yml
└── README.md
```

---

## 13. Riesgos y mitigación

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| Dataset limitado | Baja precisión | Embeddings pre-entrenados + data augmentation + validación cruzada. |
| Documentos en formatos no-texto | Usuario frustrado | v1 sólo texto; v2 agregar OCR. |
| Textos muy largos | Timeout / OOM | Truncar a 512 tokens por chunk, promediar embeddings. |
| Modelo sesgado | Clasificaciones erróneas | Balance de clases + revisión humana del dataset. |
| Latencia de SBERT en CPU | > 1s | Caché de embeddings, batch en lotes grandes. |

---

## 14. Métricas de éxito

- **Técnicas**: F1-score ≥ 0.85, latencia p95 < 1 s, cobertura de tests ≥ 80%.
- **Producto**: demo funcional end-to-end, OpenAPI navegable, despliegue con un solo `docker-compose up`.
- **Académicas**: entregables alineados a cronograma original (8 semanas).
