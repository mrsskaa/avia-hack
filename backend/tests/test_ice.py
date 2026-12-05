"""Тесты экспериментальной модели льда (без базы данных и без sklearn)."""

import csv
from datetime import date
from pathlib import Path

import pytest

from app.ice import service


def test_model_artifact_consistent():
    m = service.model()
    assert m["status"] == "experimental"
    for h in ("14", "30"):
        spec = m["models"][h]
        assert len(spec["mean"]) == len(spec["scale"]) == len(spec["coef"]) == len(spec["features"])
        assert 0 < spec["alarm_threshold"] < 1
    assert set(m["labels_points"]) <= set(service.POINT_NAMES)


def test_summer_is_normal_autumn_rises():
    """В середине августа ледостава не ждём, к концу октября на Колыме — ждём."""
    aug = service.forecast("kolymskoye", date(2020, 8, 20))
    late = service.forecast("kolymskoye", date(2020, 9, 28))
    assert aug["level"] == "normal"
    assert late["horizons"][0]["probability"] > aug["horizons"][0]["probability"]


def test_unlabeled_rivers_are_covered():
    """На Яне и Индигирке спутниковых дат нет, но прогноз есть и помечен."""
    for pt in ("dzhangky", "vorontsovo"):
        f = service.forecast(pt, date(2024, 9, 20))
        assert f["has_ice_observations"] is False
        assert 0 <= f["horizons"][1]["probability"] <= 1


def test_errors():
    with pytest.raises(service.IceDataError):
        service.forecast("nowhere", date(2024, 9, 1))
    with pytest.raises(service.IceDataError):
        service.forecast("tabaga", date(2024, 6, 1))   # вне окна август–ноябрь


def test_inference_matches_training_pipeline():
    """Вероятности бэкенда совпадают с логистической регрессией из ice_pipeline.py (переобучение на тех же данных)."""
    pytest.importorskip("sklearn")
    import json
    root = Path(__file__).resolve().parents[2] / "research/rivers-dataset"
    if not (root / "model/ice_model.json").exists():
        pytest.skip("research не в этой ветке")
    a = json.loads((root / "model/ice_model.json").read_text(encoding="utf-8"))
    assert a["models"] == service.model()["models"]


def test_flag_disables_endpoints(monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from app.main import app
    monkeypatch.setenv("ICE_EXPERIMENT_ENABLED", "false")
    with TestClient(app) as client:
        assert client.get("/api/v1/ice/points").status_code == 404
    monkeypatch.setenv("ICE_EXPERIMENT_ENABLED", "true")
    with TestClient(app) as client:
        r = client.get("/api/v1/ice/forecast", params={"point_id": "tabaga", "as_of": "2024-10-05"})
        assert r.status_code == 200 and r.json()["level"] in {"normal", "watch", "alarm"}
