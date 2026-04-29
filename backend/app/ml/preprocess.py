"""Normalización de texto en runtime (backend).

Idéntico a `ml-training/src/preprocess.py` para garantizar que el
texto que vectoriza la API tenga el mismo shape que el usado al
entrenar.
"""
from __future__ import annotations

import re
import unicodedata

_RE_URL = re.compile(r"https?://\S+|www\.\S+")
_RE_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_RE_PHONE = re.compile(r"\+?\d[\d\s\-().]{7,}\d")
_RE_MULTISPACE = re.compile(r"\s+")


def normalize_text(text: str, max_chars: int = 50_000) -> str:
    if not isinstance(text, str):
        raise TypeError("normalize_text espera str")
    text = unicodedata.normalize("NFKC", text)
    text = _RE_URL.sub(" ", text)
    text = _RE_EMAIL.sub(" ", text)
    text = _RE_PHONE.sub(" ", text)
    text = _RE_MULTISPACE.sub(" ", text).strip()
    if len(text) > max_chars:
        text = text[:max_chars]
    return text
