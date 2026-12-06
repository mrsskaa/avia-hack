"""Интеграционные тесты API на настоящем PostgreSQL.

Нужна доступная база (настройки как у приложения, база NORTHWAY_TEST_DB, по умолчанию northway_test).
Тест пересоздаёт её, применяет миграции и дважды запускает загрузку. Без базы тесты пропускаются.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select, text

from app.config import Settings

BACKEND = Path(__file__).resolve().parents[1]
TEST_DB = os.environ.get("NORTHWAY_TEST_DB", "northway_test")


def _admin_engine():
    settings = Settings()
    url = settings.database_url.set(database="postgres")
    return create_engine(url, isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 2})


def _run(*args):
    env = {**os.environ, "POSTGRES_DB": TEST_DB}
    subprocess.run([sys.executable, "-m", *args], cwd=BACKEND, env=env, check=True, capture_output=True)


@pytest.fixture(scope="module")
def client():
    try:
        admin = _admin_engine()
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)'))
            conn.execute(text(f'CREATE DATABASE "{TEST_DB}" OWNER "{Settings().postgres_user}"'))
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"PostgreSQL недоступен: {exc}")
    _run("alembic", "upgrade", "head")
    for _ in range(2):
        _run("app.corridors.load")
        _run("app.operations.load")
    os.environ["POSTGRES_DB"] = TEST_DB
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c
    os.environ.pop("POSTGRES_DB", None)


def count(table: str) -> int:
    settings = Settings()
    engine = create_engine(settings.database_url.set(database=TEST_DB))
    with engine.connect() as conn:
        return conn.execute(select(func.count()).select_from(text(table))).scalar_one()


def test_catalog_and_demo_loaded_once(client):
    assert client.get("/api/v1/corridors/yana").status_code == 200
    assert count("corridor_segments") == 7
    assert count("shipments") == 8
    assert count("shipment_events") == 40


def test_shipments_and_network(client):
    items = client.get("/api/v1/shipments", params={"corridor_id": "yana", "as_of": "2026-08-05"}).json()
    by_id = {s["id"]: s for s in items}
    assert by_id["NH-014"]["status"] == "risk"
    assert by_id["NH-021"]["status"] == "delayed"
    assert by_id["NH-025"]["status"] == "no_data"
    net = client.get("/api/v1/corridors/yana/network").json()
    for leg in net["legs"]:
        assert len(leg["geometry"]) >= 2
        lats = [p[0] for p in leg["geometry"]]
        lngs = [p[1] for p in leg["geometry"]]
        assert all(55 < x < 75 for x in lats) and all(100 < y < 145 for y in lngs)  # порядок lat/lng
        assert max(lats) - min(lats) + max(lngs) - min(lngs) > 0
    assert client.get("/api/v1/shipments", params={"corridor_id": "nope"}).status_code == 404


def test_calculation_idempotent_and_scenarios_survive_reload(client):
    body = {"shipment_id": "NH-014", "as_of": "2026-08-05"}
    first = client.post("/api/v1/calculations", json=body)
    second = client.post("/api/v1/calculations", json=body)
    assert first.status_code == 201 and second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    calc = first.json()
    vid = calc["variants"][1]["id"]
    s1 = client.post("/api/v1/scenarios", json={"calculation_id": calc["id"], "variant_id": vid})
    s2 = client.post("/api/v1/scenarios", json={"calculation_id": calc["id"], "variant_id": vid})
    assert s1.status_code == 201 and s2.status_code == 200 and s1.json()["id"] == s2.json()["id"]
    assert client.post("/api/v1/scenarios", json={"calculation_id": calc["id"], "variant_id": "base"}).status_code == 422
    assert client.post("/api/v1/scenarios", json={"calculation_id": calc["id"], "variant_id": "x"}).status_code == 422
    # повторная загрузка демоданных не трогает сценарии и расчёты
    _run("app.operations.load")
    _run("alembic", "upgrade", "head")
    listed = client.get("/api/v1/scenarios").json()
    assert [x["id"] for x in listed] == [s1.json()["id"]]
    again = client.get(f"/api/v1/calculations/{calc['id']}").json()
    assert again["variants"] == calc["variants"]
    assert client.delete(f"/api/v1/scenarios/{s1.json()['id']}").status_code == 204
    assert client.delete(f"/api/v1/scenarios/{s1.json()['id']}").status_code == 404


def test_forecast_endpoints(client):
    fc = client.get("/api/v1/shipments/NH-014/forecast", params={"as_of": "2026-08-05"}).json()
    signal = next(s for s in fc["low_water_signals"] if s["point_id"] == "dzhangky")
    direct = client.get("/api/v1/risk/forecast", params={
        "point_id": "dzhangky", "as_of": "2026-08-04", "version": "until_2025",
    }).json()
    assert signal["model_version"] == direct["model_version"]
    assert signal["horizons"] == [
        {k: h[k] for k in ("horizon_days", "probability")} for h in direct["horizons"]
    ]
    assert fc["leg_id"] == "bar" and fc["threshold_cm"] == 300
    raw = client.get("/api/v1/forecasts", params={"segment_id": "lower-lena"}).json()
    assert raw["availability"] == "no_data"
    none = client.get("/api/v1/shipments/NH-031/forecast").json()
    assert none["segments"] == []


def test_assistant_does_not_store_calculations_or_scenarios(client):
    before = count("calculations"), count("scenarios")
    response = client.post("/api/v1/assistant/ask", json={
        "shipment_id": "NH-014", "question": "Что если отправить на неделю позже?",
    })
    assert response.status_code == 200
    assert response.json()["mode"] == "fallback"
    assert "what_if" in response.json()["tools_used"]
    assert before == (count("calculations"), count("scenarios"))


def test_parallel_calculations_create_one_result(client):
    from concurrent.futures import ThreadPoolExecutor

    def request_calculation(_):
        return client.post("/api/v1/calculations", json={"shipment_id": "NH-014", "as_of": "2026-08-06"})

    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(request_calculation, range(4)))
    assert sorted(r.status_code for r in responses) == [200, 200, 200, 201]
    assert len({r.json()["id"] for r in responses}) == 1


def test_scenario_delete_is_scoped_to_creator_and_old_saves_are_readable(client):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.operations.models import scenarios

    calc = client.post("/api/v1/calculations", json={"shipment_id": "NH-014", "as_of": "2026-08-05"}).json()
    body = {"calculation_id": calc["id"], "variant_id": calc["variants"][1]["id"]}
    mine = client.post("/api/v1/scenarios", json=body).json()
    assert mine["can_delete"]
    with TestClient(app) as colleague:
        listed = {r["id"]: r for r in colleague.get("/api/v1/scenarios").json()}
        assert not listed[mine["id"]]["can_delete"]
        assert colleague.delete("/api/v1/scenarios/" + mine["id"]).status_code == 404
        own = colleague.post("/api/v1/scenarios", json=body).json()
        assert own["id"] != mine["id"] and own["can_delete"]
        assert colleague.delete("/api/v1/scenarios/" + own["id"]).status_code == 204

    # Legacy rows have no verified browser owner.
    with create_engine(Settings().database_url.set(database=TEST_DB)).begin() as conn:
        conn.execute(scenarios.update().where(scenarios.c.id == mine["id"]).values(owner_hash=None))
    assert not next(r for r in client.get("/api/v1/scenarios").json() if r["id"] == mine["id"])["can_delete"]
    assert client.delete("/api/v1/scenarios/" + mine["id"]).status_code == 404
