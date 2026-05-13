"""Diagnóstico rápido del endpoint /api/v1/predictions/{id}.

Útil para confirmar si el backend que está respondiendo en una URL dada
ya tiene el fix que añade ``text``, ``text_hash`` y ``source`` al
detalle de una predicción.

Uso:
    python scripts/check_predictions_endpoint.py http://localhost:8000

Sin argumentos asume http://localhost:8000.
"""
from __future__ import annotations

import json
import sys
import urllib.request

REQUIRED_KEYS = {"text", "text_hash", "source"}


def get_json(url: str, *, method: str = "GET", payload: dict | None = None) -> dict:
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main(base: str) -> int:
    base = base.rstrip("/")
    print(f"→ Probando backend en {base}\n")

    # 1) /health
    try:
        health = get_json(f"{base}/health")
    except Exception as exc:  # noqa: BLE001
        print(f"❌ No pude llamar a /health: {exc}")
        return 2
    print(f"  /health  status={health.get('status')}  model_version={health.get('model_version')}")

    # 2) Crear una predicción de prueba.
    text = "PRUEBA DEBUG - Factura de prueba para verificar el campo text en el detalle."
    try:
        created = get_json(f"{base}/api/v1/classify", method="POST", payload={"text": text})
    except Exception as exc:  # noqa: BLE001
        print(f"❌ Falló POST /classify: {exc}")
        return 2
    pid = created.get("prediction_id")
    print(f"  /classify → prediction_id = {pid}")

    # 3) Pedir el detalle.
    try:
        detail = get_json(f"{base}/api/v1/predictions/{pid}")
    except Exception as exc:  # noqa: BLE001
        print(f"❌ Falló GET /predictions/{{id}}: {exc}")
        return 2

    keys = set(detail.keys())
    print(f"  /predictions/{{id}} keys = {sorted(keys)}\n")

    missing = REQUIRED_KEYS - keys
    if missing:
        print("✗ FALLA: el response NO trae los campos esperados:", sorted(missing))
        print()
        print("  → El proceso del backend probablemente está corriendo con código viejo.")
        print("  → Solución: reiniciar el backend.")
        print()
        print("    Local (uvicorn):  Ctrl+C  y volver a lanzar  uvicorn app.main:app --reload")
        print("    Docker:           docker-compose build backend && docker-compose up -d backend")
        return 1

    if detail.get("text") != text:
        print("⚠️  El campo text está, pero su valor no coincide con lo que se envió.")
        print(f"   esperado: {text!r}")
        print(f"   recibido: {detail.get('text')!r}")
        return 1

    print("✓ OK: el endpoint expone correctamente text / text_hash / source.")
    print(f"   text       = {detail['text'][:60]}{'…' if len(detail['text']) > 60 else ''}")
    print(f"   text_hash  = {detail['text_hash'][:16]}…")
    print(f"   source     = {detail['source']}")
    return 0


if __name__ == "__main__":
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    sys.exit(main(base_url))
