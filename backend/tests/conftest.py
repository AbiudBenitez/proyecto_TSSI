"""Fixtures comunes de pytest.

Configuración clave:
- Usamos SQLite en un archivo temporal por test session (aislado).
- Injectamos un `FakeClassifier` que imita la interfaz de
  `ClassifierService` sin cargar SBERT (tests rápidos + deterministas).
"""
from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from pathlib import Path

import pytest


# ── Variables de entorno antes de importar la app ────────────────────
# Usamos /tmp para evitar problemas de permisos en sistemas donde el
# mount del proyecto sea read-only para ciertos inodos.
import tempfile as _tempfile
TEST_DB_PATH = Path(_tempfile.gettempdir()) / "sicad_pytest.sqlite3"
if TEST_DB_PATH.exists():
    try:
        TEST_DB_PATH.unlink()
    except OSError:
        pass
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["APP_ENV"] = "development"
os.environ["APP_DEBUG"] = "false"

# Import diferido tras fijar el entorno.
from fastapi.testclient import TestClient  # noqa: E402

from app.core.categories import CATEGORY_CODES  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.ml.classifier import PredictionResult  # noqa: E402
from app.services import model_version_service  # noqa: E402


# ── Fake classifier ──────────────────────────────────────────────────
class FakeClassifier:
    """Clasificador determinista basado en palabras clave por categoría.

    Suficiente para validar contratos, persistencia y paginación.
    """

    version = "v0.test"
    algorithm = "fake-rule-based (tests)"

    KEYWORDS: dict[str, list[str]] = {
        "CONTABLE": ["factura", "balance", "iva", "ingresos", "asiento", "cfdi"],
        "TECNICO": ["servidor", "latencia", "voltaje", "firmware", "endpoint"],
        "SOPORTE": ["ticket", "error", "no puedo", "incidencia", "password", "contraseña"],
        "ADMINISTRATIVO": ["oficio", "memorando", "circular", "convoca", "horario"],
    }

    def __init__(self) -> None:
        self._loaded = True

    def load(self) -> None:  # pragma: no cover - no-op
        self._loaded = True

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @property
    def classes(self) -> list[str]:
        return list(CATEGORY_CODES)

    def predict(self, text: str) -> PredictionResult:
        low = text.lower()
        scores = {
            code: sum(kw in low for kw in kws) for code, kws in self.KEYWORDS.items()
        }
        # Base uniform mínima para evitar 0 en todas.
        for k in scores:
            scores[k] += 0.1
        total = sum(scores.values())
        probs = {k: v / total for k, v in scores.items()}

        top = max(probs, key=probs.get)
        return PredictionResult(
            category=top,
            confidence=probs[top],
            probabilities=probs,
            model_version=self.version,
            text_normalized=text.strip()[:50_000],
            text_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        )


# ── Fixtures ─────────────────────────────────────────────────────────
@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    """Cliente FastAPI con modelo falso pre-cargado."""
    fake = FakeClassifier()

    # Reemplazamos el classifier inyectado por el lifespan.
    with TestClient(app) as c:
        app.state.classifier = fake
        app.state.model_loaded = True
        app.state.model_version = fake.version

        # Registrar la ModelVersion en BD para que `classify_and_persist` funcione.
        from pathlib import Path as _P
        with SessionLocal() as db:
            model_version_service.ensure_active_model_version(
                db,
                version=fake.version,
                algorithm=fake.algorithm,
                artifact_path=_P("/tmp/fake-model.joblib"),
            )

        yield c


@pytest.fixture(autouse=True)
def _cleanup_predictions_after_each_test():
    """Limpia Document/Prediction entre tests para aislarlos."""
    yield
    from app.models.document import Document
    from app.models.prediction import Prediction

    with SessionLocal() as db:
        db.query(Prediction).delete()
        db.query(Document).delete()
        db.commit()
