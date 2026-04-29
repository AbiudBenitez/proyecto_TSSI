"""Evaluación detallada de un modelo entrenado.

Carga el artefacto `.joblib`, corre predicciones sobre el split de
test (o un CSV arbitrario) y emite un reporte legible + matriz de
confusión en consola.

Ejecutar:
    python -m src.evaluate --version v1.0.0
    python -m src.evaluate --version v1.0.0 --dataset path/to/test.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

from src.categories import CATEGORY_CODES
from src.encoder import get_encoder
from src.preprocess import normalize_text
from src.train import load_dataset, DATA_CSV, ARTIFACTS_DIR, PROCESSED_DIR


def _print_confusion_matrix(cm: np.ndarray, labels: list[str]) -> None:
    header = "        " + "  ".join(f"{lbl[:6]:>6}" for lbl in labels)
    print(header)
    for i, row in enumerate(cm):
        print(f"{labels[i][:6]:>6}  " + "  ".join(f"{v:>6}" for v in row))


def evaluate(version: str, dataset: Path | None = None) -> None:
    artifact_path = ARTIFACTS_DIR / f"{version}.joblib"
    if not artifact_path.exists():
        raise FileNotFoundError(f"Artefacto no encontrado: {artifact_path}")

    print(f"📦 Cargando artefacto: {artifact_path}")
    artifact = joblib.load(artifact_path)
    clf = artifact["classifier"]
    encoder_name = artifact["encoder_name"]

    csv_path = dataset or (PROCESSED_DIR / "test.csv")
    if not csv_path.exists():
        # Fallback al dataset crudo si no hay splits persistidos.
        csv_path = DATA_CSV

    print(f"📄 Dataset   : {csv_path}")
    texts, labels = load_dataset(csv_path)
    texts = [normalize_text(t) for t in texts]

    print(f"🧠 Encoder   : {encoder_name}")
    encoder = get_encoder(encoder_name)

    print("🔤 Generando embeddings…")
    X = encoder.encode(texts, show_progress=True)

    print("🎯 Prediciendo…")
    y_pred = clf.predict(X).tolist()

    print("\n══ Reporte de clasificación ══")
    print(classification_report(labels, y_pred, labels=CATEGORY_CODES, zero_division=0, digits=4))

    print("══ Matriz de confusión (filas=real, columnas=predicho) ══")
    cm = confusion_matrix(labels, y_pred, labels=CATEGORY_CODES)
    _print_confusion_matrix(cm, CATEGORY_CODES)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluar modelo SI-CAD.")
    parser.add_argument("--version", type=str, default="v1.0.0")
    parser.add_argument("--dataset", type=Path, default=None)
    args = parser.parse_args()
    evaluate(args.version, dataset=args.dataset)


if __name__ == "__main__":  # pragma: no cover
    main()
