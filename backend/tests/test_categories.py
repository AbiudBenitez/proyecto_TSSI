"""Pruebas del endpoint /api/v1/categories."""
from __future__ import annotations


def test_list_categories_has_four(client):
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    items = response.json()
    codes = {c["code"] for c in items}
    assert codes == {"CONTABLE", "TECNICO", "SOPORTE", "ADMINISTRATIVO"}
    for c in items:
        assert c["name"]
        assert c["description"]
