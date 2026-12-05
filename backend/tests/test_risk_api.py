"""HTTP-тесты эндпоинтов /api/v1/risk (без базы: роутер не использует PostgreSQL)."""

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)  # без with: lifespan с подключением к БД не запускается


def test_points_and_model():
    assert {p["point_id"] for p in client.get("/api/v1/risk/points").json()} >= {"tura", "dzhangky"}
    m = client.get("/api/v1/risk/model").json()
    assert set(m["horizons"]) == {"14", "30"}


def test_forecast_and_errors():
    r = client.get("/api/v1/risk/forecast", params={"point_id": "tura", "as_of": "2026-07-02", "version": "until_2025"})
    assert r.status_code == 200 and r.json()["level"] in {"watch", "alarm"}
    assert client.get("/api/v1/risk/forecast", params={"point_id": "x", "as_of": "2026-07-02"}).status_code == 404


def test_timeline_and_scenario():
    r = client.get("/api/v1/risk/timeline", params={"point_id": "tura", "date_from": "2026-06-01", "date_to": "2026-08-31"})
    assert r.status_code == 200 and len(r.json()) > 80
    s = client.get("/api/v1/risk/scenarios/tura-2026").json()
    assert s["scenarios"]["base"]["saved_rub"] > 0
