"""Wrapper delgado alrededor de `sentence-transformers`.

Se separa del entrenamiento y de la inferencia para:
- cargar el modelo una sola vez (singleton por proceso),
- mantener consistencia entre entrenamiento y producción
  (mismo modelo, misma normalización).
"""
from __future__ import annotations

from functools import lru_cache
from typing import Iterable

import numpy as np


DEFAULT_MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


class Encoder:
    """Encoder de oraciones basado en MiniLM multilingüe.

    Produce embeddings L2-normalizados de dimensión 384.
    """

    def __init__(self, model_name: str = DEFAULT_MODEL_NAME):
        self.model_name = model_name
        self._model = None  # lazy

    def _load(self):
        if self._model is None:
            # Import diferido: evita pagar el costo de importar torch si no se usa.
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
        return self._model

    @property
    def dim(self) -> int:
        return int(self._load().get_sentence_embedding_dimension())

    def encode(
        self,
        texts: Iterable[str] | str,
        batch_size: int = 32,
        show_progress: bool = False,
    ) -> np.ndarray:
        """Devuelve la matriz de embeddings. Normalizados para usar cosine.

        Shape: (n_texts, dim).
        """
        model = self._load()
        if isinstance(texts, str):
            texts = [texts]

        embeddings = model.encode(
            list(texts),
            batch_size=batch_size,
            show_progress_bar=show_progress,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return np.asarray(embeddings, dtype=np.float32)


@lru_cache(maxsize=2)
def get_encoder(model_name: str = DEFAULT_MODEL_NAME) -> Encoder:
    """Singleton por nombre de modelo (útil para no re-cargar en tests)."""
    return Encoder(model_name)
