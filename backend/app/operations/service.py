"""Сборка ответов API из контекста коридора и результата расчёта."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import uuid
from datetime import date, datetime

from sqlalchemy import Connection, select
from sqlalchemy.dialects.postgresql import insert

from .context import CorridorContext
from .engine import ALGORITHM_VERSION, calculate, evaluate_status, fmt_day
from .models import calculation_variants, calculations, scenarios

MODE_LABEL = {"river": "Река", "sea": "Море", "air": "Авиа", "winter_road": "Зимник"}


def _interp(geometry: list[list[float]], frac: float) -> tuple[float, float]:
    pts = [tuple(p) for p in geometry]
    if len(pts) == 1 or frac <= 0:
        return pts[0]
    if frac >= 1:
        return pts[-1]
    seg = [((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in zip(pts, pts[1:])]
    target = sum(seg) * frac
    for (a, b), d in zip(zip(pts, pts[1:]), seg):
        if target <= d and d > 0:
            t = target / d
            return (round(a[0] + (b[0] - a[0]) * t, 4), round(a[1] + (b[1] - a[1]) * t, 4))
        target -= d
    return pts[-1]


def network(ctx: CorridorContext) -> dict:
    shown = [n for n in ctx.nodes if n["show"]]
    lats = [n["lat"] for n in shown] + [p[0] for r in ctx.leg_rows for p in r["geometry"]]
    lngs = [n["lng"] for n in shown] + [p[1] for r in ctx.leg_rows for p in r["geometry"]]
    return {
        "corridor_id": ctx.corridor_id,
        "nodes": ctx.nodes,
        "legs": ctx.leg_rows,
        "bounds": ((min(lats) - 0.4, min(lngs) - 0.6), (max(lats) + 0.4, max(lngs) + 0.6)),
    }


def summary(ctx: CorridorContext, shipment_id: str, as_of: date, detail: bool = False) -> dict:
    inp = ctx.calc_input(shipment_id, as_of)
    ev = evaluate_status(inp)
    s = ctx.shipments[shipment_id]
    st = ev["status"]
    node_names = {n["id"]: n["name"] for n in ctx.nodes}
    lots = ev["lots"]
    plan = s.plan

    position = None
    active = lots[0] if lots else None
    if active:
        if active.transit_leg:
            leg = ctx.legs[active.transit_leg]
            step = plan[active.plan_index]
            vessel = ctx.vessels.get(step.vessel_id or "")
            geometry = next(r["geometry"] for r in ctx.leg_rows if r["id"] == leg.id)
            dur = max(1, -(-(leg.length_km or 1) // vessel.speed_km_day)) if vessel else None
            frac = min(0.95, (as_of - active.departed_on).days / dur) if dur and active.departed_on else 0.5
            lat, lng = _interp(geometry, frac)
            position = {"lat": lat, "lng": lng}
        elif active.node and active.plan_index > 0:
            node = next(n for n in ctx.nodes if n["id"] == active.node)
            position = {"lat": node["lat"], "lng": node["lng"]}

    if st["status"] in ("no_data", "delivered"):
        position = None
    next_index = active.plan_index if active else len(plan) - 1
    next_step = plan[min(next_index, len(plan) - 1)] if plan else None
    vessel = ctx.vessels.get(next_step.vessel_id or "") if next_step else None
    transport = vessel.name if vessel else "Нет данных о судне"
    mode = MODE_LABEL[ctx.legs[next_step.leg_id].mode] if next_step else "—"

    out = {
        "id": s.id,
        "corridor_id": ctx.corridor_id,
        "as_of": as_of,
        "cargo": s.cargo,
        "cargo_group": s.cargo_group,
        "category": s.category,
        "consignee": s.consignee,
        "volume_t": s.volume_t,
        "origin_id": s.origin,
        "destination_id": s.destination,
        "destination_name": node_names.get(s.destination, s.destination),
        "due_on": s.due_on,
        "status": st["status"],
        "status_reason": st["reason"],
        "status_cause": st.get("cause"),
        "finance": st.get("finance"),
        "completion_on": ev["completion_on"],
        "problem_leg_id": st["problem_leg"],
        "window_closes_on": st["window_closes_on"],
        "planned_passage_on": st["planned_passage_on"],
        "plan_legs": [p.leg_id for p in plan],
        "transport": transport,
        "mode": mode,
        "position": position,
        "last_known_on": ev["position"]["last_known_on"],
        "delivered_t": ev["position"]["delivered_t"],
    }
    if not detail:
        return out

    base_steps = {}
    for lot in ev["base"]["lots"]:
        for stp in lot["steps"]:
            base_steps.setdefault(stp["leg_id"], stp)
    first_open = min((lot.plan_index for lot in lots), default=len(plan))
    transit_steps = {lot.plan_index for lot in lots if lot.transit_leg}
    waiting_steps = {lot.plan_index for lot in lots if lot.node and lot.plan_index > 0}
    stages = []
    for i, step in enumerate(plan):
        leg = ctx.legs[step.leg_id]
        v = ctx.vessels.get(step.vessel_id or "")
        bs = base_steps.get(step.leg_id)
        when = fmt_day(date.fromisoformat(bs["depart_on"])) if bs and bs["depart_on"] else (fmt_day(step.depart_on) if step.depart_on else "дата не рассчитана")
        state = ""
        if i < first_open and i not in transit_steps:
            state = "done"
        if i in transit_steps or i in waiting_steps:
            state = "now"
        if st["problem_leg"] == step.leg_id and state != "done":
            state = "risk"
        meta_parts = [v.name if v else "судно не указано", ("в пути с " + fmt_day(lots[0].departed_on)) if i in transit_steps and lots[0].departed_on else when]
        if i in waiting_steps:
            meta_parts[1] = f"ожидает выхода, план {when}"
        stages.append({"leg_id": leg.id, "label": leg.name, "meta": " · ".join(meta_parts), "state": state})
    done = st["status"] == "delivered"
    finish = ev["completion_on"]
    stages.append(
        {
            "leg_id": None,
            "label": "Приёмка",
            "meta": f"{node_names.get(s.destination, s.destination)} · "
            + (fmt_day(date.fromisoformat(out["last_known_on"])) if done and out["last_known_on"] else ("прогноз " + fmt_day(finish) if finish else "план " + fmt_day(s.due_on))),
            "state": "done" if done else "",
        }
    )
    out.update(
        stages=stages,
        position_detail=ev["position"],
        base_plan=ev["base"],
        note=ctx.shipment_rows[shipment_id].get("note", ""),
    )
    return out


def shipment_forecast(ctx: CorridorContext, shipment_id: str, as_of: date) -> dict:
    inp = ctx.calc_input(shipment_id, as_of)
    ev = evaluate_status(inp)
    st = ev["status"]
    s = ctx.shipments[shipment_id]
    leg_id = st["problem_leg"]
    remaining = {p.leg_id for p in s.plan[min((lot.plan_index for lot in ev["lots"]), default=len(s.plan)):]}
    signals = list({sig["point_id"]: sig for lid, sig in inp.low_water_signals.items() if lid in remaining}.values())
    if leg_id is None:
        leg_id = next((p.leg_id for p in s.plan if p.leg_id in remaining and ctx.legs[p.leg_id].depth_checked), None)
    if leg_id is None:
        return {"shipment_id": s.id, "as_of": as_of, "leg_id": None, "leg_name": None, "draft_cm": None, "threshold_cm": None, "planned_passage_on": None, "window_closes_on": None, "segments": [], "low_water_signals": signals}
    leg = ctx.legs[leg_id]
    step = next((x for lot in ev["base"]["lots"] for x in lot["steps"] if x["leg_id"] == leg_id), None)
    draft = step["draft_cm"] if step else None
    segments = [fc for seg, fc in inp.forecasts.items() if seg in leg.segment_ids]
    return {
        "shipment_id": s.id,
        "as_of": as_of,
        "low_water_signals": signals,
        "leg_id": leg.id,
        "leg_name": leg.name,
        "draft_cm": draft,
        "threshold_cm": draft + ctx.parameters.keel_clearance_cm if draft is not None else None,
        "planned_passage_on": (step["depart_on"] if step else None) or st["planned_passage_on"],
        "window_closes_on": st["window_closes_on"],
        "segments": [forecast_payload(fc) for fc in segments],
    }


def forecast_payload(fc) -> dict:
    return {
        "corridor_id": fc.corridor_id,
        "segment_id": fc.segment_id,
        "metric": fc.metric,
        "unit": fc.unit,
        "issued_at": fc.issued_at,
        "source": fc.source,
        "version": fc.version,
        "availability": fc.availability,
        "reason": fc.reason,
        "points": [
            {"date": p.on, "value": p.value, "lower": p.lower, "upper": p.upper, "observed": p.observed}
            for p in fc.points
        ],
    }


def _jsonable(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if dataclasses.is_dataclass(value):
        return {k: _jsonable(v) for k, v in dataclasses.asdict(value).items()}
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, (list, tuple, set, frozenset)):
        items = [_jsonable(v) for v in value]
        return sorted(items, key=json.dumps) if isinstance(value, (set, frozenset)) else items
    return value


def snapshot(inp) -> dict:
    """Снимок использованных данных: только то, что известно на момент решения."""
    s = inp.shipment
    events = [e for e in s.events if e.known_at <= inp.decision_at]
    used_legs = {p.leg_id for p in s.plan} | {lid for v in inp.vessels.values() for lid in v.legs}
    return _jsonable(
        {
            "algorithm_version": ALGORITHM_VERSION,
            "corridor_id": inp.corridor_id,
            "decision_at": inp.decision_at,
            "shipment": dataclasses.replace(s, events=tuple(events)),
            "legs": {k: v for k, v in inp.legs.items() if k in used_legs},
            "segments": inp.segments,
            "vessels": inp.vessels,
            "bookings": inp.bookings,
            "forecasts": inp.forecasts,
            "low_water_signals": inp.low_water_signals,
            "parameters": inp.parameters,
        }
        | ({"finance": inp.finance} if inp.finance is not None else {})
    )


def create_calculation(conn: Connection, ctx: CorridorContext, shipment_id: str, as_of: date) -> tuple[dict, bool]:
    inp = ctx.calc_input(shipment_id, as_of)
    snap = snapshot(inp)
    digest = hashlib.sha256(json.dumps(snap, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    existing = conn.execute(select(calculations).where(calculations.c.input_hash == digest)).mappings().one_or_none()
    if existing:
        return calculation_out(conn, existing), False
    result = calculate(inp)
    calc_id = str(uuid.uuid4())
    stmt = insert(calculations).values(
        id=calc_id,
        corridor_id=ctx.corridor_id,
        shipment_id=shipment_id,
        as_of=as_of,
        decision_at=inp.decision_at,
        algorithm_version=ALGORITHM_VERSION,
        input_hash=digest,
        input_snapshot=snap,
        result=_jsonable({k: v for k, v in result.items() if k != "variants"}),
    ).on_conflict_do_nothing(index_elements=["input_hash"]).returning(calculations.c.id)
    inserted = conn.execute(stmt).first()
    if inserted:
        conn.execute(
            insert(calculation_variants),
            [{"calculation_id": calc_id, "id": v["id"], "position": i, "payload": _jsonable(v)} for i, v in enumerate(result["variants"])],
        )
    row = conn.execute(select(calculations).where(calculations.c.input_hash == digest)).mappings().one()
    return calculation_out(conn, row), inserted is not None


def calculation_out(conn: Connection, row) -> dict:
    variants = conn.execute(
        select(calculation_variants.c.payload)
        .where(calculation_variants.c.calculation_id == row["id"])
        .order_by(calculation_variants.c.position)
    ).scalars().all()
    r = row["result"]
    return {
        "id": row["id"],
        "corridor_id": row["corridor_id"],
        "shipment_id": row["shipment_id"],
        "as_of": row["as_of"],
        "decision_at": row["decision_at"],
        "algorithm_version": row["algorithm_version"],
        "input_hash": row["input_hash"],
        "created_at": row["created_at"],
        "result_status": r["result_status"],
        "reason": r["reason"],
        "ranking_rule": r["ranking_rule"],
        "tradeoff": r["tradeoff"],
        "shipment_status": r["shipment_status"],
        "position": r["position"],
        "variants": list(variants),
        "rejected": r["rejected"],
    }


def scenario_row_out(row, as_of: date) -> dict:
    return {
        "id": row["id"],
        "calculation_id": row["calculation_id"],
        "variant_id": row["variant_id"],
        "shipment_id": row["shipment_id"],
        "as_of": as_of,
        "name": row["name"],
        "created_at": row["created_at"],
    }

