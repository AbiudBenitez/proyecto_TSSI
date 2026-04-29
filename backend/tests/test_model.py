"""Pruebas del endpoint /api/v1/model/active."""
from __future__ import annotations


def test_active_model(client):
    resp = client.get("/api/v1/model/active")
    assert resp.status_code == 200
    body = resp.json()
    assert body["version"] == "v0.test"
    assert body["is_active"] is True
    assert body["algorithm"]
