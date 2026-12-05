"""Загрузка детерминированных демоданных. Повторный запуск обновляет те же записи и не трогает
расчёты и сохранённые сценарии."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import Connection, delete, tuple_
from sqlalchemy.dialects.postgresql import insert

from ..config import Settings
from ..database import create_database_engine
from .models import (
    forecast_series,
    op_legs,
    op_nodes,
    op_parameters,
    shipment_events,
    shipment_plan_steps,
    shipments,
    vessel_bookings,
    vessels,
)

DATA_DIR = Path(__file__).with_name("data")
DEMO_FILES = ("yana-demo.json",)


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def rows_from_demo(data: dict) -> dict[str, list[dict]]:
    cid = data["corridor_id"]
    return {
        "op_parameters": [
            {"corridor_id": cid, "key": p["key"], "value": p["value"], "unit": p["unit"], "assumption": p["assumption"], "note": p.get("note", "")}
            for p in data["parameters"]
        ],
        "op_nodes": [
            {
                "corridor_id": cid,
                "id": n["id"],
                "name": n["name"],
                "kind": n["kind"],
                "lat": n["lat"],
                "lng": n["lng"],
                "catalog_node_id": n.get("catalog_node_id"),
                "show": n.get("show", True),
                "label_left": n.get("label_left", False),
                "assumption": n.get("assumption", False),
            }
            for n in data["nodes"]
        ],
        "op_legs": [
            {
                "corridor_id": cid,
                "id": leg["id"],
                "name": leg["name"],
                "from_node_id": leg["from"],
                "to_node_id": leg["to"],
                "mode": leg["mode"],
                "catalog_segment_ids": leg["segments"],
                "length_km": leg["length_km"],
                "length_assumption": leg["length_assumption"],
                "depth_checked": leg["depth_checked"],
                "open_from": _d(leg["open_from"]),
                "open_to": _d(leg["open_to"]),
                "geometry": leg["geometry"],
                "position": i + 1,
                "assumption": leg["assumption"],
                "note": leg.get("note", ""),
            }
            for i, leg in enumerate(data["legs"])
        ],
        "vessels": [
            {
                "corridor_id": cid,
                "id": v["id"],
                "name": v["name"],
                "kind": v["kind"],
                "cargo_kinds": v["cargo"],
                "capacity_t": v["capacity_t"],
                "draft_empty_cm": v["draft_empty_cm"],
                "draft_full_cm": v["draft_full_cm"],
                "speed_km_day": v["speed_km_day"],
                "day_rate_rub": v["day_rate_rub"],
                "rate_rub_t_km": v["rate_rub_t_km"],
                "leg_ids": v["legs"],
                "base_node_id": v["base_node"],
                "assumption": v["assumption"],
            }
            for v in data["vessels"]
        ],
        "vessel_bookings": [
            {"corridor_id": cid, "id": b["id"], "vessel_id": b["vessel_id"], "shipment_id": b["shipment_id"], "starts_on": _d(b["starts_on"]), "ends_on": _d(b["ends_on"])}
            for b in data["bookings"]
        ],
        "shipments": [
            {
                "id": s["id"],
                "corridor_id": cid,
                "cargo": s["cargo"],
                "cargo_group": s["cargo_group"],
                "cargo_kind": s["cargo_kind"],
                "category": s["category"],
                "consignee": s["consignee"],
                "volume_t": s["volume_t"],
                "origin_node_id": s["origin"],
                "destination_node_id": s["destination"],
                "due_on": _d(s["due_on"]),
                "note": s.get("stock_note", ""),
            }
            for s in data["shipments"]
        ],
        "shipment_plan_steps": [
            {"shipment_id": s["id"], "position": i + 1, "leg_id": p["leg"], "vessel_id": p["vessel"], "depart_on": _d(p["depart_on"])}
            for s in data["shipments"]
            for i, p in enumerate(s["plan"])
        ],
        "shipment_events": [
            {
                "shipment_id": s["id"],
                "id": e["id"],
                "kind": e["kind"],
                "leg_id": e.get("leg"),
                "node_id": e.get("node"),
                "vessel_id": e.get("vessel"),
                "tonnes": e.get("tonnes"),
                "occurred_at": _dt(e["occurred_at"]),
                "known_at": _dt(e["known_at"]),
                "until_on": _d(e.get("until")),
                "note": e.get("note", ""),
            }
            for s in data["shipments"]
            for e in s["events"]
        ],
        "forecast_series": [
            {
                "corridor_id": cid,
                "segment_id": f["segment_id"],
                "metric": f["metric"],
                "unit": f["unit"],
                "params": {k: f[k] for k in ("pieces", "noise_cm", "band_base_cm", "band_per_day_cm", "missing_observations")},
                "assumption": f["assumption"],
                "note": f.get("note", ""),
            }
            for f in data["forecast_series"]
        ],
    }


TABLES = {
    "op_parameters": op_parameters,
    "op_nodes": op_nodes,
    "op_legs": op_legs,
    "vessels": vessels,
    "vessel_bookings": vessel_bookings,
    "shipments": shipments,
    "shipment_plan_steps": shipment_plan_steps,
    "shipment_events": shipment_events,
    "forecast_series": forecast_series,
}


def upsert(conn: Connection, table, rows: list[dict]) -> None:
    if not rows:
        return
    stmt = insert(table).values(rows)
    pk = [c.name for c in table.primary_key.columns]
    conn.execute(
        stmt.on_conflict_do_update(
            index_elements=pk,
            set_={c.name: stmt.excluded[c.name] for c in table.columns if not c.primary_key},
        )
    )


def prune_children(conn: Connection, rows: dict[str, list[dict]]) -> None:
    """Удаляет этапы и события демопоставок, которых больше нет в файле."""
    ids = [s["id"] for s in rows["shipments"]]
    for name, keys in (("shipment_plan_steps", ("shipment_id", "position")), ("shipment_events", ("shipment_id", "id"))):
        table = TABLES[name]
        keep = [tuple(r[k] for k in keys) for r in rows[name]]
        cols = tuple_(*(table.c[k] for k in keys))
        stmt = delete(table).where(table.c.shipment_id.in_(ids))
        if keep:
            stmt = stmt.where(cols.not_in(keep))
        conn.execute(stmt)


def load_demo(conn: Connection) -> int:
    count = 0
    for name in DEMO_FILES:
        data = json.loads((DATA_DIR / name).read_text(encoding="utf-8"))
        rows = rows_from_demo(data)
        for key in ("op_parameters", "op_nodes", "op_legs", "vessels", "vessel_bookings", "shipments", "shipment_plan_steps", "shipment_events", "forecast_series"):
            upsert(conn, TABLES[key], rows[key])
        prune_children(conn, rows)
        count += len(rows["shipments"])
    return count


def main() -> None:
    engine = create_database_engine(Settings())
    try:
        with engine.begin() as conn:
            count = load_demo(conn)
    finally:
        engine.dispose()
    print(f"Loaded operational demo data for {count} shipments")


if __name__ == "__main__":
    main()
