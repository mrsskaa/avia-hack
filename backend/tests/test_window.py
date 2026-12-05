"""Агрегатор окна навигации: вода + лёд → p_окно, уровень и причина."""

from datetime import date

import pytest

from app.ice import service as ice
from app.risk import service as water
from app.window import service


def test_formula_is_probability_that_not_everything_is_fine():
    assert service.combine(0.0, 0.0) == 0.0
    assert service.combine(0.2, 0.5) == pytest.approx(1 - 0.8 * 0.5)
    assert service.combine(1.0, 0.3) == 1.0
    assert service.combine(0.3, 0.4) >= max(0.3, 0.4)


def test_thresholds_are_honest_aggregator_thresholds():
    assert service.thresholds() == {14: 0.30, 30: 0.53}
    v = service.config()["validation"]["14"]["основные посты"]
    assert v["агрегатор"]["CSI"] > v["только вода"]["CSI"]
    assert v["агрегатор"]["FAR"] < v["только вода"]["FAR"]


def test_without_ice_aggregator_equals_water_model():
    """Флаг выключен: ответ агрегатора совпадает с основной моделью воды один в один."""
    for point, on in [("tura", date(2026, 7, 2)), ("tabaga", date(2026, 9, 20)), ("dzhangky", date(2026, 8, 4))]:
        w = water.forecast(point, on, "until_2025")
        a = service.forecast(point, on, "until_2025", use_ice=False)
        assert a["mode"] == "water_only" and a["level"] == w["level"]
        assert a["model_version"] == w["model_version"]
        assert [(h["probability"], h["threshold"], h["alarm"]) for h in a["horizons"]] == [
            (h["probability"], h["threshold"], h["alarm"]) for h in w["horizons"]]


def test_ice_only_inside_decision_window():
    early = service.forecast("tabaga", date(2026, 8, 10), use_ice=True)
    assert early["mode"] == "water_only" and "15.08–31.10" in early["ice_note"]
    inside = service.forecast("tabaga", date(2026, 9, 20), use_ice=True)
    assert inside["mode"] == "water_and_ice" and inside["ice"] is not None


def test_combined_probabilities_levels_and_cause():
    thr = service.thresholds()
    for point in ("tabaga", "kolymskoye", "tura", "dzhangky"):
        day = date(2026, 8, 15)
        while day <= date(2026, 10, 31):
            f = service.forecast(point, day, use_ice=True)
            w = {h["horizon_days"]: h for h in f["water"]["horizons"]}
            i = {h["horizon_days"]: h for h in f["ice"]["horizons"]}
            for h in f["horizons"]:
                d = h["horizon_days"]
                assert h["p_water"] == w[d]["probability"] and h["p_ice"] == i[d]["probability"]
                assert h["probability"] == pytest.approx(service.combine(h["p_water"], h["p_ice"]), abs=1e-4)
                assert h["probability"] >= max(h["p_water"], h["p_ice"]) - 1e-4
                assert h["alarm"] == (h["probability"] >= thr[d])
            assert f["level"] == service.level_of(f["horizons"][0]["alarm"], f["horizons"][1]["alarm"])
            assert (f["cause"] is None) == (f["level"] == "normal")
            if f["cause"] == "ice":
                assert any(x["alarm"] for x in i.values())
            day = date.fromordinal(day.toordinal() + 7)


def test_ice_cause_appears_in_autumn():
    causes = {d["cause"] for p in ("tabaga", "kolymskoye", "dzhangky")
              for d in service.timeline(p, date(2025, 8, 15), date(2025, 10, 31), use_ice=True)}
    assert causes & {"ice", "water_and_ice"}


def test_errors_and_points():
    with pytest.raises(service.WindowDataError):
        service.forecast("nowhere", date(2026, 9, 1))
    pts = {p["point_id"]: p for p in service.points()}
    assert set(pts) == set(water.POINT_NAMES)
    assert all(p["ice_available"] for p in pts.values())
    assert pts["tabaga"]["has_ice_observations"] and not pts["dzhangky"]["has_ice_observations"]
    assert set(ice.POINT_NAMES) >= set(water.POINT_NAMES)


def test_engine_signals_use_aggregator(monkeypatch):
    from helpers import yana_context

    monkeypatch.setattr(service, "ice_enabled", lambda: False)
    off = yana_context().calc_input("NH-014", date(2026, 9, 10)).low_water_signals
    assert {s["mode"] for s in off.values()} == {"water_only"}
    monkeypatch.setattr(service, "ice_enabled", lambda: True)
    on = yana_context().calc_input("NH-014", date(2026, 9, 10)).low_water_signals
    assert {s["mode"] for s in on.values()} == {"water_and_ice"}
    assert all("water" not in s and "ice" not in s for s in on.values())   # короткая форма для движка


def test_window_endpoints(monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from app.main import app
    monkeypatch.setenv("ICE_EXPERIMENT_ENABLED", "false")
    with TestClient(app) as client:
        r = client.get("/api/v1/window/forecast", params={"point_id": "tabaga", "as_of": "2025-09-20"})
        assert r.status_code == 200 and r.json()["mode"] == "water_only"
    monkeypatch.setenv("ICE_EXPERIMENT_ENABLED", "true")
    with TestClient(app) as client:
        r = client.get("/api/v1/window/forecast", params={"point_id": "tabaga", "as_of": "2025-09-20"})
        assert r.status_code == 200 and r.json()["mode"] == "water_and_ice"
        assert client.get("/api/v1/window/model").json()["thresholds"] == {"14": 0.30, "30": 0.53}
        tl = client.get("/api/v1/window/timeline", params={"point_id": "tura", "date_from": "2026-08-15", "date_to": "2026-09-15"})
        assert tl.status_code == 200 and len(tl.json()) == 32
        assert client.get("/api/v1/window/forecast", params={"point_id": "x", "as_of": "2025-09-20"}).status_code == 404
        assert client.get("/api/v1/window/scenarios/yana-indigirka-2026").json()["as_is"]["undelivered_by_river_t"] == 56000


def test_yana_indigirka_2026_replay_matches_live_aggregator_and_real_outcome():
    s = service.scenario_yana_indigirka_2026()
    assert s["as_is"]["undelivered_by_river_t"] == 41000 + 15000          # реальный итог: 148→107 и 51→36 тыс. т
    assert 1.35e9 < s["as_is"]["extra_vs_river_rub"] < 1.5e9              # реально «более 1,4 млрд ₽»
    for river, post in (("yana", "dzhangky"), ("indigirka", "vorontsovo")):
        r = s["rivers"][river]
        assert r["post"] == post
        alarm = date.fromisoformat(r["aggregator"]["alarm"])
        assert alarm < date.fromisoformat(r["closure_fact"])               # тревога до закрытия окна
        live = service.forecast(post, alarm, "until_2025", use_ice=True)
        assert live["level"] == "alarm"                                    # тот же сигнал, что отдаёт API
    base, cautious = s["scenarios"]["base"], s["scenarios"]["cautious"]
    assert base["saved_rub"] > cautious["saved_rub"] > 0
    assert s["comparison"]["module_base"]["saved_rub"] > s["comparison"]["water_only"]["saved_rub"] > 0
