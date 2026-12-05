"""Тесты инференса ML-модели маловодья (без базы данных и без sklearn)."""

from datetime import date

import pytest

from app.risk import service


def test_model_artifact_consistent():
    m = service.model()
    for version in service.MODEL_VERSIONS:
        for h in ("14", "30"):
            spec = m["models"][version][h]
            n = len(spec["features"])
            assert len(spec["mean"]) == len(spec["scale"]) == len(spec["coef"]) == n
            assert 0 < spec["alarm_threshold"] < 1
    assert set(m["q_nav_m3s"]) == set(service.POINT_NAMES)


def test_probability_in_range_and_explained():
    f = service.forecast("tura", date(2026, 7, 10))
    for h in f["horizons"]:
        assert 0 <= h["probability"] <= 1
        assert len(h["factors"]) == 5
    assert f["level"] in {"normal", "watch", "alarm"}


def test_tura_2026_signal_before_window_closes():
    """Модель, не видевшая 2026 год, поднимает сигнал раньше, чем расход ушёл ниже Q_nav (27.07)."""
    tl = service.timeline("tura", date(2026, 6, 9), date(2026, 7, 27), "until_2025")
    first_signal = next(d for d in tl if d["level"] != "normal")
    first_below = next(d for d in tl if d["q_m3s"] < d["q_nav_m3s"])
    assert first_signal["date"] < first_below["date"]
    assert (date.fromisoformat(first_below["date"]) - date.fromisoformat(first_signal["date"])).days >= 14


def test_high_water_is_normal():
    f = service.forecast("tura", date(2026, 6, 8), "until_2025")  # пик половодья
    assert f["level"] == "normal"


def test_unknown_point_and_missing_date():
    with pytest.raises(service.RiskDataError):
        service.forecast("nowhere", date(2026, 7, 1))
    with pytest.raises(service.RiskDataError):
        service.forecast("tura", date(2015, 7, 1))


def test_scenario_has_savings_in_both_scenarios():
    s = service.scenario_tura_2026()
    assert s["closure_fact"] == "2026-07-27"
    for sc in s["scenarios"].values():
        assert 0 < sc["saved_rub"] < s["as_is"]["total_rub"]
    assert s["logistics"]["shipments"][0]["assumption"] is True


def test_inference_matches_training_pipeline():
    """Вероятности в бэкенде совпадают с ретроспективой, посчитанной пайплайном."""
    import csv
    path = service.DATA.parent.parent.parent.parent / "research/rivers-dataset/data/synthetic/tura_2026_timeline.csv"
    if not path.exists():
        pytest.skip("research не в этой ветке")
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    for r in rows[::10]:
        f = service.forecast("tura", date.fromisoformat(r["date"]), "until_2025")
        assert abs(f["horizons"][0]["probability"] - float(r["p14"])) < 1e-3
        assert abs(f["horizons"][1]["probability"] - float(r["p30"])) < 1e-3
