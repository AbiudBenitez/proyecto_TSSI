"""Entrenamiento OFFLINE del clasificador SI-CAD.

Variante pensada para entornos sin acceso a internet / sin GPU: en lugar de
usar ``sentence-transformers`` (que requiere descargar ~500 MB), emplea un
encoder TF-IDF + Truncated SVD y **lo persiste dentro del artefacto**,
junto con el clasificador. De esta forma el backend puede cargarlo tal
cual y realizar inferencia sin dependencias extra.

El resultado es un ``.joblib`` auto-contenido que el `ClassifierService`
reconoce por el campo ``encoder_kind == "tfidf-svd"``.

Uso::

    python -m src.train_offline --version v1.0.0

Las métricas se escriben junto al artefacto en
``ml-training/artifacts/<version>_metrics.json``.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression

# Importamos TfidfSvdEncoder desde el backend para que joblib serialice
# la referencia con un fully-qualified name que el runtime pueda
# resolver luego en producción (`app.ml.encoder_offline.TfidfSvdEncoder`).
_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
from app.ml.encoder_offline import TfidfSvdEncoder  # noqa: E402

from src.categories import CATEGORY_CODES  # noqa: E402
from src.train import (  # noqa: E402
    ARTIFACTS_DIR,
    DATA_CSV,
    PROCESSED_DIR,
    RANDOM_STATE,
    compute_metrics,
    load_dataset,
    stratified_splits,
)


# ─────────────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────────────


@dataclass
class OfflineTrainConfig:
    version: str = "v1.0.0"
    dim: int = 384
    max_features: int = 8000
    test_size: float = 0.15
    val_size: float = 0.15
    C: float = 2.0
    max_iter: int = 1000
    class_weight: str = "balanced"


# ─────────────────────────────────────────────────────────────
# Entrenamiento
# ─────────────────────────────────────────────────────────────


def train_offline(cfg: OfflineTrainConfig, csv_path: Path = DATA_CSV) -> Path:
    print(f"📦 Cargando dataset: {csv_path}")
    texts, labels = load_dataset(csv_path)
    print(f"   Total: {len(texts)} muestras")

    print("✂️  Estratificando splits 70/15/15…")
    (X_tr, y_tr), (X_va, y_va), (X_te, y_te) = stratified_splits(
        texts, labels, cfg.test_size, cfg.val_size
    )
    print(f"   train={len(X_tr)}  val={len(X_va)}  test={len(X_te)}")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, (X, y) in {
        "train": (X_tr, y_tr),
        "val": (X_va, y_va),
        "test": (X_te, y_te),
    }.items():
        with (PROCESSED_DIR / f"{name}.csv").open(
            "w", encoding="utf-8", newline=""
        ) as fh:
            w = csv.writer(fh, quoting=csv.QUOTE_ALL)
            w.writerow(["text", "label"])
            w.writerows(zip(X, y))

    print(f"🧠 Entrenando encoder TF-IDF + SVD (dim={cfg.dim})…")
    encoder = TfidfSvdEncoder(dim=cfg.dim, max_features=cfg.max_features).fit(X_tr)

    print("🔤 Transformando splits a embeddings…")
    E_tr = encoder.encode(X_tr)
    E_va = encoder.encode(X_va)
    E_te = encoder.encode(X_te)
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

    print(
        f"   Val  f1_macro = {val_metrics['f1_macro']:.4f}  "
        f"acc = {val_metrics['accuracy']:.4f}"
    )
    print(
        f"   Test f1_macro = {test_metrics['f1_macro']:.4f}  "
        f"acc = {test_metrics['accuracy']:.4f}"
    )

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = ARTIFACTS_DIR / f"{cfg.version}.joblib"
    metrics_path = ARTIFACTS_DIR / f"{cfg.version}_metrics.json"

    artifact = {
        "version": cfg.version,
        "algorithm": f"TF-IDF(1-2) + TruncatedSVD({cfg.dim}) + LogisticRegression",
        "encoder_kind": "tfidf-svd",            # ← reconocido por el backend
        "encoder_name": "tfidf-svd (offline)",  # descriptivo
        "encoder": encoder,                     # ← encoder auto-contenido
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
    parser = argparse.ArgumentParser(description="Entrenar SI-CAD (offline).")
    parser.add_argument("--version", type=str, default="v1.0.0")
    parser.add_argument("--dim", type=int, default=384)
    parser.add_argument("--max-features", type=int, default=8000)
    parser.add_argument("--C", dest="C", type=float, default=2.0)
    parser.add_argument("--max-iter", type=int, default=1000)
    parser.add_argument("--dataset", type=Path, default=DATA_CSV)
    args = parser.parse_args()

    cfg = OfflineTrainConfig(
        version=args.version,
        dim=args.dim,
        max_features=args.max_features,
        C=args.C,
        max_iter=args.max_iter,
    )
    train_offline(cfg, csv_path=args.dataset)


if __name__ == "__main__":  # pragma: no cover
    main()
