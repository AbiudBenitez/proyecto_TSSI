"""Smoke test del pipeline de entrenamiento.

Valida extremo a extremo la pipeline SIN descargar SBERT, reemplazando
el encoder real por un TF-IDF ligero. Sirve para CI rápido y asegura
que la lógica de splits, entrenamiento y métricas funciona.

Uso:
    python -m tests.smoke_train
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sklearn.feature_extraction.text import TfidfVectorizer

from src import encoder as encoder_mod  # noqa: E402
from src import train as train_mod  # noqa: E402
from src.train import TrainConfig, train  # noqa: E402


class TfidfFakeEncoder:
    """Stand-in ligero de SBERT — vectoriza con TF-IDF + SVD a 128-dim.

    Sólo para validar la pipeline en entornos sin GPU / sin SBERT.
    """

    def __init__(self, dim: int = 128):
        self._vec = TfidfVectorizer(max_features=4000, ngram_range=(1, 2))
        from sklearn.decomposition import TruncatedSVD
        self._svd = TruncatedSVD(n_components=dim, random_state=42)
        self._fitted = False
        self.dim = dim
        self.model_name = "tfidf-svd-128 (smoke)"

    def _fit(self, texts: list[str]) -> None:
        X = self._vec.fit_transform(texts)
        self._svd.fit(X)
        self._fitted = True

    def encode(self, texts, batch_size: int = 32, show_progress: bool = False):
        if not self._fitted:
            self._fit(list(texts))
        X = self._vec.transform(list(texts))
        emb = self._svd.transform(X).astype(np.float32)
        # Normalización L2.
        norms = np.linalg.norm(emb, axis=1, keepdims=True) + 1e-9
        return emb / norms


def run() -> None:
    # Monkey-patch: reemplazamos `get_encoder` con un factory TF-IDF
    # tanto en el módulo encoder como en el namespace ya importado por train.
    fake = TfidfFakeEncoder()
    encoder_mod.get_encoder = lambda *args, **kwargs: fake  # type: ignore[assignment]
    train_mod.get_encoder = lambda *args, **kwargs: fake    # type: ignore[assignment]

    cfg = TrainConfig(version="v0.0.0-smoke")
    artifact_path = train(cfg)
    assert artifact_path.exists(), "No se creó el artefacto"
    print("\n✅ SMOKE OK — pipeline de entrenamiento válido.")


if __name__ == "__main__":  # pragma: no cover
    run()
