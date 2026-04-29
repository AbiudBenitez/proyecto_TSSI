"""Servicio de clasificación en producción.

Encapsula:
- la carga del artefacto `.joblib` producido por `ml-training/src/train.py`,
- la carga del encoder SBERT (una sola vez, a memoria),
- el método `predict(text)` que devuelve categoría + probabilidades.

El servicio se instancia una vez por proceso (en el lifespan de
FastAPI) y se inyecta como dependencia a los endpoints.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import joblib
import numpy as np

from app.core.logging import get_logger
from app.ml.preprocess import normalize_text


log = get_logger(__name__)


@dataclass
class PredictionResult:
    """Resultado puro de la inferencia (sin persistencia)."""

    category: str
    confidence: float
    probabilities: dict[str, float]
    model_version: str
    text_normalized: str
    text_hash: str


class EncoderProtocol(Protocol):
    """Interfaz mínima esperada de un encoder (permite inyectar fakes en tests)."""

    def encode(self, texts, batch_size: int = ..., show_progress: bool = ...) -> np.ndarray: ...


class ClassifierService:
    """Wrapper de alto nivel del pipeline de inferencia."""

    def __init__(
        self,
        artifact_path: Path,
        *,
        encoder: EncoderProtocol | None = None,
        max_chars: int = 50_000,
    ):
        self.artifact_path = Path(artifact_path)
        self._artifact: dict[str, Any] | None = None
        self._encoder = encoder
        self._max_chars = max_chars

    # ── Ciclo de vida ──

    def load(self) -> None:
        """Carga el artefacto y el encoder en memoria. Idempotente."""
        if self._artifact is not None:
            return
        if not self.artifact_path.exists():
            raise FileNotFoundError(
                f"Artefacto del modelo no encontrado: {self.artifact_path}. "
                "Entrena el modelo con: `python -m src.train` en ml-training/."
            )

        log.info("classifier.load.start", path=str(self.artifact_path))
        artifact = joblib.load(self.artifact_path)
        self._artifact = artifact

        if self._encoder is None:
            # Dos modos de artefacto soportados:
            #   1. "tfidf-svd": el encoder está embebido en el propio .joblib
            #      → útil para despliegues offline / CI.
            #   2. SBERT (default): se descarga el modelo multilingüe por
            #      su nombre (requiere red/caché de HuggingFace).
            kind = artifact.get("encoder_kind")
            if kind == "tfidf-svd" and artifact.get("encoder") is not None:
                self._encoder = artifact["encoder"]
            else:
                from sentence_transformers import SentenceTransformer

                name = artifact["encoder_name"]
                model = SentenceTransformer(name)

                class _SBERTEncoder:
                    def encode(
                        self,
                        texts,
                        batch_size: int = 32,
                        show_progress: bool = False,
                    ) -> np.ndarray:
                        if isinstance(texts, str):
                            texts = [texts]
                        out = model.encode(
                            list(texts),
                            batch_size=batch_size,
                            show_progress_bar=show_progress,
                            convert_to_numpy=True,
                            normalize_embeddings=True,
                        )
                        return np.asarray(out, dtype=np.float32)

                self._encoder = _SBERTEncoder()

        log.info(
            "classifier.load.done",
            version=self.version,
            classes=list(self.classes),
            dim=self._artifact.get("embedding_dim"),
        )

    # ── Propiedades ──

    @property
    def is_loaded(self) -> bool:
        return self._artifact is not None

    @property
    def version(self) -> str:
        self._require_loaded()
        return self._artifact["version"]  # type: ignore[index]

    @property
    def algorithm(self) -> str:
        self._require_loaded()
        return self._artifact["algorithm"]  # type: ignore[index]

    @property
    def classes(self) -> list[str]:
        self._require_loaded()
        return list(self._artifact["classes"])  # type: ignore[index]

    # ── Inferencia ──

    def predict(self, text: str) -> PredictionResult:
        """Ejecuta el pipeline completo sobre un texto y devuelve el resultado."""
        self._require_loaded()

        normalized = normalize_text(text, max_chars=self._max_chars)
        if not normalized:
            raise ValueError("El texto normalizado está vacío.")

        text_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()

        assert self._encoder is not None  # garantizado por _require_loaded
        embedding = self._encoder.encode([normalized])
        clf = self._artifact["classifier"]  # type: ignore[index]

        # probabilidades por clase alineadas con `clf.classes_`
        probs = clf.predict_proba(embedding)[0]
        classes = list(clf.classes_)
        prob_map = {cls: float(p) for cls, p in zip(classes, probs)}

        top_idx = int(np.argmax(probs))
        category = classes[top_idx]
        confidence = float(probs[top_idx])

        return PredictionResult(
            category=category,
            confidence=confidence,
            probabilities=prob_map,
            model_version=self.version,
            text_normalized=normalized,
            text_hash=text_hash,
        )

    # ── Helpers internos ──

    def _require_loaded(self) -> None:
        if self._artifact is None or self._encoder is None:
            raise RuntimeError(
                "ClassifierService no está cargado. Llama a `load()` primero."
            )
