# SI-CAD — Pipeline de ML (offline)

Este módulo entrena y evalúa el modelo de clasificación multiclase que usa el backend. Es **independiente** de la API: se ejecuta una vez (o tras cambios en el dataset) y produce un artefacto `.joblib` + métricas JSON que la API carga al arrancar.

## Flujo

```
generate_dataset  ──►  preprocess  ──►  encoder (SBERT)  ──►  train  ──►  evaluate
     │                                                            │
     ▼                                                            ▼
 data/raw/dataset.csv                                    artifacts/vX.Y.Z.joblib
                                                         artifacts/vX.Y.Z_metrics.json
```

## Quickstart

```bash
cd ml-training
python -m src.generate_dataset          # genera data/raw/dataset.csv
python -m src.train --version v1.0.0    # entrena y guarda el artefacto
python -m src.evaluate --version v1.0.0 # reporte detallado de métricas
```

## Estructura

```
ml-training/
├── data/
│   ├── raw/                   # dataset generado (CSV)
│   └── processed/             # splits train/val/test
├── src/
│   ├── __init__.py
│   ├── categories.py          # catálogo canónico
│   ├── generate_dataset.py    # generador sintético
│   ├── preprocess.py          # normalización de texto
│   ├── encoder.py             # wrapper de sentence-transformers
│   ├── train.py               # entrenamiento + persistencia
│   └── evaluate.py            # métricas sobre test
├── artifacts/                 # modelos versionados (.joblib)
└── README.md
```

## Hiperparámetros

- Encoder: `paraphrase-multilingual-MiniLM-L12-v2` (384-dim).
- Clasificador: `LogisticRegression(max_iter=1000, class_weight="balanced", C=2.0)`.
- Split: 70/15/15 estratificado, `random_state=42`.
- Dataset objetivo: ≥ 250 muestras por clase.
