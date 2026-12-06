"""Финансовое правило: контракт и оплата → сдвиг отгрузки → срок, навигация и окно по ML."""

from dataclasses import replace
from datetime import date

from app.finance import service as finance
from app.operations.engine import calculate, evaluate_status

from helpers import yana_context

NORMS = {"contract_to_loading_days": 10, "payment_to_loading_days": 3}


def rec(**kw):
    return {"known_on": "2026-06-01", "contract": {"status": "signed"}, "payment": {"status": "paid"},
            "norms": NORMS, "source": "test"} | kw


def test_rule_shift_from_payment_and_contract():
    ok = finance.assess(rec(), date(2026, 7, 1), date(2026, 7, 10))
    assert ok["status"] == "ok" and ok["shift_days"] == 0
    late_pay = finance.assess(rec(payment={"status": "overdue", "due_on": "2026-07-01", "expected_on": "2026-07-12"}),
                              date(2026, 7, 5), date(2026, 7, 10))
    assert late_pay["status"] == "shift" and late_pay["ready_on"] == date(2026, 7, 15) and late_pay["shift_days"] == 5
    no_contract = finance.assess(rec(contract={"status": "pending", "expected_on": "2026-07-08"}), date(2026, 7, 1), date(2026, 7, 10))
    assert no_contract["ready_on"] == date(2026, 7, 18) and no_contract["shift_days"] == 8
    unknown = finance.assess(rec(contract={"status": "pending"}), date(2026, 7, 1), date(2026, 7, 10))
    assert unknown["status"] == "blocked" and unknown["shift_days"] is None


def test_record_not_visible_before_known_on():
    assert finance.record("yana", "NH-031", date(2026, 8, 2)) is None
    assert finance.record("yana", "NH-031", date(2026, 8, 3))["payment"]["status"] == "overdue"
    assert finance.record("nope", "NH-031", date(2026, 8, 3)) is None


def test_overdue_payment_turns_on_track_into_risk_without_logistics_variants():
    ctx = yana_context()
    before = evaluate_status(ctx.calc_input("NH-031", date(2026, 8, 2)))["status"]
    assert before["status"] == "on_track" and before["finance"] is None
    r = calculate(ctx.calc_input("NH-031", date(2026, 8, 5)))
    st = r["shipment_status"]
    assert st["status"] == "risk" and st["reason"].startswith("Финансы:")
    assert st["finance"]["shift_days"] == 8 and st["finance"]["ready_by"] == date(2026, 8, 7)
    assert r["result_status"] == "no_feasible_alternative" and [v["id"] for v in r["variants"]] == ["base"]


def test_finance_ignored_after_departure_and_for_paid_shipments():
    ctx = yana_context()
    assert evaluate_status(ctx.calc_input("NH-014", date(2026, 8, 5)))["status"]["finance"] is None   # судно вышло
    early = evaluate_status(ctx.calc_input("NH-014", date(2026, 7, 20)))["status"]
    assert early["finance"]["status"] == "ok" and early["reason"].startswith("21.08")             # причина — глубина


def test_shift_into_ml_window_closure_is_flagged():
    """Сдвиг отгрузки переносит речной проход за горизонт, в котором ML ждёт закрытия окна."""
    ctx = yana_context()
    inp = ctx.calc_input("NH-011", date(2026, 7, 15))
    assert evaluate_status(inp)["status"]["status"] == "on_track"
    sig = {"point_id": "tabaga", "name": "Табага (Якутск)", "as_of": "2026-07-14", "level": "alarm", "cause": "ice",
           "mode": "water_and_ice", "model_version": "test",
           "horizons": [{"horizon_days": 14, "probability": 0.6, "alarm": True, "factors": []},
                        {"horizon_days": 30, "probability": 0.8, "alarm": True, "factors": []}]}
    pay = rec(payment={"status": "overdue", "due_on": "2026-07-10", "expected_on": "2026-07-30"})
    st = evaluate_status(replace(inp, finance=pay, low_water_signals={"lena": sig}))["status"]
    assert st["status"] == "risk" and st["problem_leg"] == "lena"
    assert any("ледостав" in x for x in st["finance"]["impact"])


def test_assistant_sees_finance_and_aggregator_cause(monkeypatch):
    from app.assistant.tools import ShipmentTools
    from app.window import service as window

    ctx = yana_context()
    fin = [e for e in ShipmentTools(ctx, "NH-031", date(2026, 8, 5)).get_shipment() if e.id == "finance"]
    assert fin and "Оплата просрочена" in fin[0].text
    assert not [e for e in ShipmentTools(ctx, "NH-014", date(2026, 7, 20)).get_shipment() if e.id == "finance"]
    monkeypatch.setattr(window, "ice_enabled", lambda: True)
    texts = [e.text for e in ShipmentTools(yana_context(), "NH-014", date(2026, 9, 10)).get_forecast()]
    assert any("моделям воды и льда" in t and "причина" in t for t in texts)


def test_future_payment_is_hidden_even_after_loading_later_slice():
    paid = finance.record("yana", "NH-011", date(2026, 7, 1))
    pending = finance.record("yana", "NH-011", date(2026, 6, 20))
    assert paid["payment"]["status"] == "paid"
    assert pending["payment"] == {"status": "pending"}
    assert finance.assess(pending, date(2026, 6, 20), None)["status"] == "blocked"


def test_readiness_limits_routes_and_whole_arrival_forecast():
    from app.operations.service import summary
    from app.assistant.tools import ShipmentTools
    from app.assistant.schemas import Change

    ctx = yana_context()
    tools = ShipmentTools(ctx, "NH-014", date(2026, 7, 20))
    tools.inp = replace(tools.inp, finance=rec(payment={"status": "pending"}))
    result = tools.calculation
    assert result["result_status"] == "no_feasible_alternative"
    assert [v["id"] for v in result["variants"]] == ["base"]
    assert result["variants"][0]["completion_on"] is None
    assert tools.what_if(Change(kind="shift", days=1))[0].id == "what_if_unavailable"

    info = summary(ctx, "NH-031", date(2026, 8, 5), detail=True)
    assert info["status_cause"] == "finance"
    assert info["due_on"] == date(2026, 8, 8)
    assert info["completion_on"] == date(2026, 8, 16)
    assert info["base_plan"]["completion_on"] == "2026-08-16"
    assert info["base_plan"]["lots"][0]["steps"][0]["depart_on"] == "2026-08-15"
    assert info["base_plan"]["delivered_by_due_t"] == 0
    assert "16.08" in info["stages"][-1]["meta"]


def test_known_payment_date_bounds_alternatives_even_when_plan_already_at_risk():
    inp = yana_context().calc_input("NH-014", date(2026, 7, 20))
    result = calculate(replace(inp, finance=rec(payment={"status": "pending", "expected_on": "2026-08-09"})))
    for variant in result["variants"]:
        for lot in variant["lots"]:
            assert lot["steps"][0]["depart_on"] >= "2026-08-12"
