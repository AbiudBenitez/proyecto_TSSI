"""Pruebas del endpoint /api/v1/predictions."""
from __future__ import annotations


def _post(client, text: str):
    return client.post("/api/v1/classify", json={"text": text})


def test_predictions_list_pagination(client):
    # Generar 3 predicciones.
    texts = [
        "Factura 001 del cliente X",
        "Oficio 45/2026 convocatoria reunión",
        "Ticket: no puedo iniciar sesión",
    ]
    ids = [ _post(client, t).json()["prediction_id"] for t in texts ]

    resp = client.get("/api/v1/predictions?limit=2&offset=0")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    # Deben venir en orden descendente por fecha → el último creado primero.
    returned_ids = [it["id"] for it in body["items"]]
    assert returned_ids == list(reversed(ids))[:2]


def test_get_prediction_by_id(client):
    text = "Balance general al 30/04/2026 - asiento contable cierre."
    pid = _post(client, text).json()["prediction_id"]
    resp = client.get(f"/api/v1/predictions/{pid}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == pid
    # El detalle expone el texto original y metadatos del documento.
    assert body["text"] == text
    assert body["text_hash"]
    assert body["source"] == "api"
    assert body["category_code"]
    assert body["model_version"]
    assert "probabilities" in body


def test_get_prediction_not_found(client):
    resp = client.get("/api/v1/predictions/does-not-exist")
    assert resp.status_code == 404
