"""Preprocesamiento mínimo de texto.

Para SBERT conviene preservar puntuación, acentos y mayúsculas
contextualmente útiles. Sólo normalizamos whitespace y eliminamos
artefactos ruidosos (URLs/emails/teléfonos) que no aportan semántica
a la clasificación.
"""
from __future__ import annotations

import re
import unicodedata

_RE_URL = re.compile(r"https?://\S+|www\.\S+")
_RE_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_RE_PHONE = re.compile(r"\+?\d[\d\s\-().]{7,}\d")
_RE_MULTISPACE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Pipeline determinista de normalización.

    - Unicode NFKC (unifica compatibilidad).
    - Elimina URLs, emails y teléfonos (ruido).
    - Colapsa espacios y recorta extremos.
    - Limita a 50k caracteres (defensa contra payloads enormes).
    """
    if not isinstance(text, str):
        raise TypeError("normalize_text espera str")

    text = unicodedata.normalize("NFKC", text)
    text = _RE_URL.sub(" ", text)
    text = _RE_EMAIL.sub(" ", text)
    text = _RE_PHONE.sub(" ", text)
    text = _RE_MULTISPACE.sub(" ", text).strip()

    # Límite defensivo (coincide con el MAX de la API).
    if len(text) > 50_000:
        text = text[:50_000]
    return text
