"""Encoder TF-IDF + SVD usado en el modo offline.

Esta clase es referenciada por los artefactos ``.joblib`` entrenados
con ``ml-training/src/train_offline.py``. Vive aquí (en el backend) para
que ``joblib.load`` pueda reconstruirla durante la inferencia sin
introducir dependencias cruzadas con el paquete de entrenamiento.

La clase se mantiene deliberadamente compacta: sólo necesita exponer el
método ``encode`` que espera ``ClassifierService``.
"""
from __future__ import annotations

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer


class TfidfSvdEncoder:
    """Encoder TF-IDF + Truncated SVD con interfaz compatible con SBERT.

    Produce embeddings densos L2-normalizados. El objeto completo
    (vectorizer + SVD ya entrenados) se serializa dentro del artefacto
    ``.joblib`` durante el entrenamiento offline.
    """

    def __init__(self, dim: int = 384, max_features: int = 8000):
        self.dim = dim
        self.max_features = max_features
        self.kind = "tfidf-svd"
        self._vectorizer = TfidfVectorizer(
            max_features=max_features,
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=2,
        )
        self._svd = TruncatedSVD(n_components=dim, random_state=42)

    def fit(self, texts: list[str]) -> "TfidfSvdEncoder":
        X = self._vectorizer.fit_transform(texts)
        n_feat = X.shape[1]
        if self._svd.n_components >= n_feat:
            self._svd.n_components = max(2, n_feat - 1)
            self.dim = self._svd.n_components
        self._svd.fit(X)
        return self

    def encode(
        self,
        texts,
        batch_size: int = 32,  # noqa: ARG002 - compatibilidad con EncoderProtocol
        show_progress: bool = False,  # noqa: ARG002
    ) -> np.ndarray:
        if isinstance(texts, str):
            texts = [texts]
        X = self._vectorizer.transform(list(texts))
        emb = self._svd.transform(X).astype(np.float32)
        norms = np.linalg.norm(emb, axis=1, keepdims=True) + 1e-9
        return emb / norms
