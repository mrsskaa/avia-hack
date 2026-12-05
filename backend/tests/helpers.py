"""Сборка контекста коридора из JSON без базы данных."""

import json
from datetime import date
from pathlib import Path

from app.operations.context import build_context
from app.operations.load import rows_from_demo

ROOT = Path(__file__).resolve().parents[1] / "app"


def yana_context(mutate=None):
    demo = json.loads((ROOT / "operations/data/yana-demo.json").read_text(encoding="utf-8"))
    catalog = json.loads((ROOT / "corridors/data/yana-2026.json").read_text(encoding="utf-8"))
    if mutate:
        mutate(demo)
    rows = rows_from_demo(demo)
    nav = []
    for r in catalog["navigation_records"]:
        r = dict(r)
        for k in ("starts_on", "ends_on"):
            r[k] = date.fromisoformat(r[k]) if r[k] else None
        nav.append(r)
    sources = {
        s["id"]: date.fromisoformat(s["document_date"]) if s["document_date"] else None
        for s in catalog["sources"]
    }
    return build_context(
        demo["corridor_id"],
        nodes=rows["op_nodes"],
        legs=rows["op_legs"],
        vessel_rows=rows["vessels"],
        booking_rows=rows["vessel_bookings"],
        parameter_rows=rows["op_parameters"],
        shipment_rows=rows["shipments"],
        step_rows=rows["shipment_plan_steps"],
        event_rows=rows["shipment_events"],
        series_rows=rows["forecast_series"],
        nav_rows=nav,
        source_dates=sources,
    )


def toy_context(depth_cm=200.0, booking=None, extra_vessels=(), events=None):
    """Небольшой вымышленный коридор: порт A — рейд B — посёлок C. Доказывает, что расчёт не привязан к Яне."""
    cid = "toy"
    nodes = [
        {"id": n, "name": n.upper(), "kind": k, "lat": lat, "lng": 10.0, "catalog_node_id": None, "show": True, "label_left": False, "assumption": True}
        for n, k, lat in (("a", "org", 60.0), ("b", "port", 61.0), ("c", "dest", 62.0))
    ]
    legs = [
        {"id": "ab", "name": "A — B", "from_node_id": "a", "to_node_id": "b", "mode": "river", "catalog_segment_ids": [], "length_km": 200, "length_assumption": True, "depth_checked": False, "open_from": date(2030, 6, 1), "open_to": date(2030, 9, 30), "geometry": [[60, 10], [61, 10]], "position": 1, "assumption": True, "note": ""},
        {"id": "bc", "name": "B — C", "from_node_id": "b", "to_node_id": "c", "mode": "river", "catalog_segment_ids": ["shoal"], "length_km": 100, "length_assumption": True, "depth_checked": True, "open_from": date(2030, 6, 1), "open_to": date(2030, 9, 30), "geometry": [[61, 10], [62, 10]], "position": 2, "assumption": True, "note": ""},
    ]
    vessel = lambda vid, legs_, cap, de, df, base=None, rate=100000.0: {  # noqa: E731
        "id": vid, "name": vid, "kind": "barge", "cargo_kinds": ["fuel"], "capacity_t": cap, "draft_empty_cm": de, "draft_full_cm": df,
        "speed_km_day": 100, "day_rate_rub": rate, "rate_rub_t_km": None, "leg_ids": legs_, "base_node_id": base, "assumption": True,
    }
    vessels = [vessel("big", ["ab", "bc"], 1000, 100, 190)] + [vessel(*v) for v in extra_vessels]
    ships = [
        {"id": "T-1", "cargo": "Топливо", "cargo_group": "Топливо", "cargo_kind": "fuel", "category": 1, "consignee": "C", "volume_t": 1000, "origin_node_id": "a", "destination_node_id": "c", "due_on": date(2030, 7, 20), "note": ""},
        {"id": "T-2", "cargo": "Топливо", "cargo_group": "Топливо", "cargo_kind": "fuel", "category": 3, "consignee": "C", "volume_t": 100, "origin_node_id": "b", "destination_node_id": "c", "due_on": date(2030, 8, 30), "note": ""},
        {"id": "T-3", "cargo": "Топливо", "cargo_group": "Топливо", "cargo_kind": "fuel", "category": 1, "consignee": "C", "volume_t": 100, "origin_node_id": "b", "destination_node_id": "c", "due_on": date(2030, 8, 30), "note": ""},
    ]
    steps = [
        {"shipment_id": "T-1", "position": 1, "leg_id": "ab", "vessel_id": "big", "depart_on": date(2030, 7, 2)},
        {"shipment_id": "T-1", "position": 2, "leg_id": "bc", "vessel_id": "big", "depart_on": None},
        {"shipment_id": "T-2", "position": 1, "leg_id": "bc", "vessel_id": "small", "depart_on": date(2030, 8, 1)},
        {"shipment_id": "T-3", "position": 1, "leg_id": "bc", "vessel_id": "small", "depart_on": date(2030, 8, 1)},
    ]
    series = [
        {"segment_id": "shoal", "metric": "available_depth", "unit": "cm", "assumption": True, "note": "",
         "params": {"pieces": [{"from": "2030-06-01", "to": "2030-10-01", "anchor": "2030-07-01", "value": depth_cm, "slope": 0.0}],
                    "noise_cm": 0, "band_base_cm": 0, "band_per_day_cm": 0, "missing_observations": []}}
    ]
    params = [{"key": "keel_clearance", "value": 10, "unit": "cm", "assumption": True, "note": ""}]
    return build_context(
        cid, nodes=nodes, legs=legs, vessel_rows=vessels, booking_rows=list(booking or []), parameter_rows=params,
        shipment_rows=ships, step_rows=steps, event_rows=list(events or []), series_rows=series, nav_rows=[], source_dates={},
    )
