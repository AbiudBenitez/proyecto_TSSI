"""Entrenamiento del clasificador SI-CAD.

Pipeline:
    1. Carga el CSV de dataset.
    2. Normaliza texto (preprocess.normalize_text).
    3. Genera embeddings con SBERT.
    4. Divide 70/15/15 estratificado.
    5. Entrena LogisticRegression.
    6. Evalúa en validación y test.
    7. Persiste el artefacto `.joblib` y `metrics.json`.

Ejecutar:
    python -m src.train --version v1.0.0
"""
from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

from src.categories import CATEGORY_CODES
from src.encoder import DEFAULT_MODEL_NAME, get_encoder
from src.preprocess import normalize_text


ML_DIR = Path(__file__).resolve().parents[1]
DATA_CSV = ML_DIR / "data" / "raw" / "dataset.csv"
ARTIFACTS_DIR = ML_DIR / "artifacts"
PROCESSED_DIR = ML_DIR / "data" / "processed"

RANDOM_STATE = 42


@dataclass
class TrainConfig:
    version: str = "v1.0.0"
    encoder_name: str = DEFAULT_MODEL_NAME
    test_size: float = 0.15
    val_size: float = 0.15  # relativo al total
    C: float = 2.0
    max_iter: int = 1000
    class_weight: str = "balanced"


# ─────────────────────────────────────────────────────────────
# Carga / splits
# ─────────────────────────────────────────────────────────────


def load_dataset(csv_path: Path) -> tuple[list[str], list[str]]:
    texts: list[str] = []
    labels: list[str] = []
    with csv_path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            label = row["label"].strip()
            if label not in CATEGORY_CODES:
                raise ValueError(f"Label desconocida en el CSV: {label}")
            texts.append(normalize_text(row["text"]))
            labels.append(label)
    if not texts:
        raise RuntimeError(f"Dataset vacío: {csv_path}")
    return texts, labels


def stratified_splits(
    texts: list[str],
    labels: list[str],
    test_size: float,
    val_size: float,
    random_state: int = RANDOM_STATE,
) -> tuple[tuple[list[str], list[str]], tuple[list[str], list[str]], tuple[list[str], list[str]]]:
    """Devuelve (train, val, test) con estratificación por clase."""
    # Primero separamos test del resto.
    X_rest, X_test, y_rest, y_test = train_test_split(
        texts, labels, test_size=test_size, stratify=labels, random_state=random_state
    )
    # val_size es relativo al total → ajustar al subset restante.
    rel_val = val_size / (1.0 - test_size)
    X_train, X_val, y_train, y_val = train_test_split(
        X_rest, y_rest, test_size=rel_val, stratify=y_rest, random_state=random_state
    )
    return (X_train, y_train), (X_val, y_val), (X_test, y_test)


# ─────────────────────────────────────────────────────────────
# Métricas
# ─────────────────────────────────────────────────────────────


def compute_metrics(y_true: list[str], y_pred: list[str], labels: list[str]) -> dict[str, Any]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "per_class": classification_report(y_true, y_pred, labels=labels, zero_division=0, output_dict=True),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
        "labels_order": labels,
    }


# ─────────────────────────────────────────────────────────────
# Entrenamiento
# ─────────────────────────────────────────────────────────────


def train(cfg: TrainConfig, csv_path: Path = DATA_CSV) -> Path:
    print(f"📦 Cargando dataset: {csv_path}")
    texts, labels = load_dataset(csv_path)
    print(f"   Total: {len(texts)} muestras")

    print("✂️  Estratificando splits 70/15/15…")
    (X_tr, y_tr), (X_va, y_va), (X_te, y_te) = stratified_splits(
        texts, labels, cfg.test_size, cfg.val_size
    )
    print(f"   train={len(X_tr)}  val={len(X_va)}  test={len(X_te)}")

    # Persistir splits para reproducibilidad.
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, (X, y) in {"train": (X_tr, y_tr), "val": (X_va, y_va), "test": (X_te, y_te)}.items():
        with (PROCESSED_DIR / f"{name}.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, quoting=csv.QUOTE_ALL)
            w.writerow(["text", "label"])
            w.writerows(zip(X, y))

    print(f"🧠 Cargando encoder: {cfg.encoder_name}")
    encoder = get_encoder(cfg.encoder_name)

    print("🔤 Generando embeddings (puede tardar la primera vez)…")
    E_tr = encoder.encode(X_tr, show_progress=True)
    E_va = encoder.encode(X_va, show_progress=True)
    E_te = encoder.encode(X_te, show_progress=True)
    print(f"   shapes: train={E_tr.shape}  val={E_va.shape}  test={E_te.shape}")

    print("🎯 Entrenando LogisticRegression…")
    clf = LogisticRegression(
        C=cfg.C,
        max_iter=cfg.max_iter,
        class_weight=cfg.class_weight,
        n_jobs=-1,
        random_state=RANDOM_STATE,
    )
    clf.fit(E_tr, y_tr)

    print("📊 Evaluando en validación y test…")
    y_va_pred = clf.predict(E_va).tolist()
    y_te_pred = clf.predict(E_te).tolist()
    val_metrics = compute_metrics(y_va, y_va_pred, CATEGORY_CODES)
    test_metrics = compute_metrics(y_te, y_te_pred, CATEGORY_CODES)

    print(f"   Val  f1_macro = {val_metrics['f1_macro']:.4f}  acc = {val_metrics['accuracy']:.4f}")
    print(f"   Test f1_macro = {test_metrics['f1_macro']:.4f}  acc = {test_metrics['accuracy']:.4f}")

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = ARTIFACTS_DIR / f"{cfg.version}.joblib"
    metrics_path = ARTIFACTS_DIR / f"{cfg.version}_metrics.json"

    artifact = {
        "version": cfg.version,
        "algorithm": "paraphrase-multilingual-MiniLM-L12-v2 + LogisticRegression",
        "encoder_name": cfg.encoder_name,
        "classifier": clf,
        "classes": list(clf.classes_),
        "embedding_dim": int(E_tr.shape[1]),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "config": asdict(cfg),
    }
    joblib.dump(artifact, artifact_path)

    metrics_payload = {
        "version": cfg.version,
        "trained_at": artifact["trained_at"],
        "val": val_metrics,
        "test": test_metrics,
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2, ensure_ascii=False))

    print(f"💾 Artefacto : {artifact_path}")
    print(f"💾 Métricas  : {metrics_path}")
    return artifact_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrenar SI-CAD.")
    parser.add_argument("--version", type=str, default="v1.0.0")
    parser.add_argument("--encoder", type=str, default=DEFAULT_MODEL_NAME)
    parser.add_argument("--dataset", type=Path, default=DATA_CSV)
    parser.add_argument("--C", dest="C", type=float, default=2.0)
    parser.add_argument("--max-iter", type=int, default=1000)
    args = parser.parse_args()

    cfg = TrainConfig(
        version=args.version,
        encoder_name=args.encoder,
        C=args.C,
        max_iter=args.max_iter,
    )
    train(cfg, csv_path=args.dataset)


if __name__ == "__main__":  # pragma: no cover
    main()
