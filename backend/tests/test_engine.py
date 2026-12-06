"""Чистые тесты расчёта без базы данных."""

import json
from datetime import date

from app.operations.engine import calculate, evaluate_status
from app.operations.forecast import ForecastRequest
from app.operations.context import decision_moment
from app.operations.service import snapshot

from helpers import toy_context, yana_context

AS_OF = date(2026, 8, 5)


def calc(ctx, sid="NH-014", as_of=AS_OF):
    return calculate(ctx.calc_input(sid, as_of))


def variant(result, vid):
    return next((v for v in result["variants"] if v["id"] == vid), None)


def set_series(demo, segment, **changes):
    s = next(x for x in demo["forecast_series"] if x["segment_id"] == segment)
    for piece in s["pieces"]:
        for k, v in changes.items():
            piece[k] = piece[k] + v if k == "value" else v


def test_nh014_base_plan_at_risk_with_window():
    st = evaluate_status(yana_context().calc_input("NH-014", AS_OF))["status"]
    assert st["status"] == "risk"
    assert st["problem_leg"] == "bar"
    assert st["window_closes_on"] == date(2026, 8, 14)
    assert st["planned_passage_on"] == date(2026, 8, 20)


def test_nh014_alternatives_ranked_and_explained():
    r = calc(yana_context())
    assert r["result_status"] == "alternatives"
    ids = [v["id"] for v in r["variants"]]
    assert ids[0] == "base" and r["variants"][0]["completion_on"] is None
    best = r["variants"][1]
    assert best["id"] == "shift-2026-08-06"
    assert best["delivered_by_due_t"] == 3200
    assert "Рекомендуется" in best["tags"]
    assert best["min_depth_margin_cm"] > 0
    split = variant(r, "split-lighters")
    assert split and split["delivered_by_due_t"] == 3200
    assert split["cost_rub"] > best["cost_rub"]
    late = variant(r, "shift-2026-08-30")
    assert late and late["delay_days"] > 0 and late["delivered_by_due_t"] == 0


def test_same_inputs_same_numbers():
    a = calc(yana_context())
    b = calc(yana_context())
    assert json.dumps(a, default=str, sort_keys=True) == json.dumps(b, default=str, sort_keys=True)


def test_shallower_forecast_removes_early_departure():
    base = calc(yana_context())
    shallow = calc(yana_context(lambda d: set_series(d, "yana-bar", value=-15)))
    assert variant(base, "shift-2026-08-06")
    assert variant(shallow, "shift-2026-08-06") is None
    reasons = " ".join(x["reason"] for x in shallow["rejected"])
    assert shallow["result_status"] in ("alternatives", "no_feasible_alternative")
    assert reasons or len(shallow["variants"]) > 1


def test_deeper_forecast_makes_plan_feasible():
    def deeper(d):
        set_series(d, "yana-bar", value=40)
        set_series(d, "yana-mouth-nizhneyansk", value=40)

    r = calc(yana_context(deeper))
    assert r["shipment_status"]["status"] == "on_track"
    assert r["result_status"] == "not_needed"
    assert [v["id"] for v in r["variants"]] == ["base"]


def test_lighters_unavailable_drop_split_variant():
    def mutate(d):
        for v in d["vessels"]:
            if v["id"] == "lighters":
                v["base_node"] = "bykov-mys"

    r = calc(yana_context(mutate))
    assert variant(r, "split-lighters") is None
    assert any(x["template"] == "split" for x in r["rejected"])


def test_missing_forecast_is_no_data_not_risk():
    def mutate(d):
        d["forecast_series"] = [s for s in d["forecast_series"] if s["segment_id"] != "yana-bar"]

    r = calc(yana_context(mutate))
    assert r["shipment_status"]["status"] == "no_data"
    assert r["result_status"] == "insufficient_data"
    assert "yana-bar" in r["reason"]


def test_stale_shipment_is_insufficient_data():
    r = calc(yana_context(), "NH-025")
    assert r["result_status"] == "insufficient_data"
    assert r["variants"][0]["is_base"]


def test_remainder_and_no_feasible_alternative():
    r = calc(yana_context(), "NH-021")
    assert r["shipment_status"]["status"] == "delayed"
    base = r["variants"][0]
    assert base["delivered_total_t"] == 2100 and base["undelivered_t"] == 3300
    assert r["result_status"] == "no_feasible_alternative"
    reasons = " ".join(x["reason"] for x in r["rejected"])
    assert "нет судов для этого груза" in reasons
    assert "ни при одной проход невозможен" in reasons


def test_no_future_leakage():
    early = yana_context().calc_input("NH-021", date(2026, 7, 29))
    snap = snapshot(early)
    assert all(e["known_at"] <= "2026-07-29T06:00:00+09:00" for e in snap["shipment"]["events"])
    st = evaluate_status(early)["status"]
    assert "недоступно" not in st["reason"]  # о поломке барж узнали 30.07
    fc = early.forecasts["yana-bar"]
    assert fc.issued_at.date() == date(2026, 7, 29)
    assert all(p.observed is False for p in fc.points if p.on > date(2026, 7, 29))
    assert all(p.lower is None for p in fc.points if p.observed)


def test_retrospective_position_in_transit():
    ev = evaluate_status(yana_context().calc_input("NH-014", date(2026, 7, 25)))
    lot = ev["position"]["lots"][0]
    assert lot["state"] == "in_transit" and lot["leg_id"] == "lena"


def test_forecast_contract_examples():
    ctx = yana_context()
    ok = ctx.provider.get(ForecastRequest("yana", "yana-bar", decision_moment(AS_OF), 30))
    assert ok.availability == "ok" and ok.unit == "cm" and ok.version and ok.issued_at
    missing = ctx.provider.get(ForecastRequest("yana", "lower-lena", decision_moment(AS_OF), 30))
    assert missing.availability == "no_data" and missing.points == ()
    gauge = ctx.provider.get(ForecastRequest("yana", "upper-lena", decision_moment(AS_OF), 30))
    assert gauge.availability == "needs_mapping" and "привязка" in gauge.reason
    observed_days = {p.on for p in ok.points if p.observed}
    assert date(2026, 8, 2) not in observed_days  # пропущенное измерение


# ---------- вымышленный коридор ----------


def test_toy_corridor_boundary_draft_passes():
    # осадка 190 + запас 10 = 200 см, глубина ровно 200 — проход допустим
    r = calc(toy_context(depth_cm=200), "T-1", date(2030, 7, 1))
    assert r["shipment_status"]["status"] == "on_track"
    r = calc(toy_context(depth_cm=199.9), "T-1", date(2030, 7, 1))
    assert r["shipment_status"]["status"] == "risk"


def test_toy_corridor_split_with_helper():
    ctx = toy_context(depth_cm=170, extra_vessels=[("small", ["bc"], 600, 50, 120, "b")])
    r = calc(ctx, "T-1", date(2030, 7, 1))
    assert r["result_status"] == "alternatives"
    ids = {v["id"] for v in r["variants"]}
    assert "split-small" in ids or "vessel-small" in ids


def test_toy_schedule_conflict_lower_priority_is_reported():
    booking = [{"vessel_id": "small", "shipment_id": "T-2", "starts_on": date(2030, 7, 3), "ends_on": date(2030, 7, 10)}]
    ctx = toy_context(depth_cm=150, extra_vessels=[("small", ["bc"], 1000, 50, 120, "b")], booking=booking)
    r = calc(ctx, "T-1", date(2030, 7, 1))
    v = variant(r, "vessel-small")
    assert v is not None
    assert v["affected"] and v["affected"][0]["shipment_id"] == "T-2"


def test_toy_schedule_conflict_higher_priority_waits():
    booking = [{"vessel_id": "small", "shipment_id": "T-3", "starts_on": date(2030, 7, 3), "ends_on": date(2030, 7, 10)}]
    ctx = toy_context(depth_cm=150, extra_vessels=[("small", ["bc"], 1000, 50, 120, "b")], booking=booking)
    r = calc(ctx, "T-1", date(2030, 7, 1))
    v = variant(r, "vessel-small")
    assert v is not None and not v["affected"]
    step = next(s for lot in v["lots"] for s in lot["steps"] if s["vessel_id"] == "small")
    assert step["depart_on"] >= "2030-07-11"


def test_vessel_search_checks_more_than_twenty_consecutive_bookings():
    from datetime import timedelta

    start = date(2030, 7, 2)
    bookings = [{"vessel_id": "big", "shipment_id": "T-3", "starts_on": start + timedelta(days=n),
                 "ends_on": start + timedelta(days=n)} for n in range(25)]
    inp = toy_context(booking=bookings).calc_input("T-1", start)
    first = evaluate_status(inp)["base"]["lots"][0]["steps"][0]
    assert first["depart_on"] == "2030-07-27"


def test_unknown_earliest_price_is_never_used_for_a_surcharge(monkeypatch):
    from app.operations.engine import Variant

    original = Variant.cost
    monkeypatch.setattr(Variant, "cost", lambda self: None if self.id == "shift-2026-08-06" else original(self))
    result = calc(yana_context())
    alts = result["variants"][1:]
    earliest = min(alts, key=lambda v: v["completion_on"])
    assert earliest["cost_rub"] is None and any(v["cost_rub"] is not None for v in alts)
    assert result["tradeoff"] is None
