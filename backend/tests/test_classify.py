"""Pruebas del endpoint /api/v1/classify."""
from __future__ import annotations

import io

import pytest


CASES = [
    ("Factura n.º 123 del cliente ACME por $1,234 + IVA.", "CONTABLE"),
    ("Reporte: latencia del servidor prod-web-01 subió a 1200ms.", "TECNICO"),
    ("Ticket: no puedo iniciar sesión, aparece error de contraseña.", "SOPORTE"),
    ("Oficio 45/2026: se convoca a reunión a las 10:00 hrs.", "ADMINISTRATIVO"),
]


@pytest.mark.parametrize("text,expected", CASES)
def test_classify_text_returns_expected_category(client, text, expected):
    resp = client.post("/api/v1/classify", json={"text": text})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["category"] == expected
    assert 0.0 <= body["confidence"] <= 1.0
    assert set(body["probabilities"].keys()) == {
        "CONTABLE", "TECNICO", "SOPORTE", "ADMINISTRATIVO"
    }
    # las probabilidades suman ~1
    total = sum(body["probabilities"].values())
    assert abs(total - 1.0) < 1e-6
    assert body["model_version"] == "v0.test"
    assert body["prediction_id"]


def test_classify_rejects_empty_text(client):
    resp = client.post("/api/v1/classify", json={"text": ""})
    assert resp.status_code == 422  # validación de Pydantic


def test_classify_rejects_huge_text(client):
    big = "x" * 60_000
    resp = client.post("/api/v1/classify", json={"text": big})
    assert resp.status_code == 422


def test_classify_file_txt(client):
    content = b"Factura n.\xc2\xba 987 por concepto de servicios. Total: $2,345."
    files = {"file": ("factura.txt", io.BytesIO(content), "text/plain")}
    resp = client.post("/api/v1/classify/file", files=files)
    assert resp.status_code == 200
    assert resp.json()["category"] == "CONTABLE"


def test_classify_file_rejects_wrong_extension(client):
    files = {"file": ("imagen.png", io.BytesIO(b"\x89PNG"), "image/png")}
    resp = client.post("/api/v1/classify/file", files=files)
    assert resp.status_code == 415
