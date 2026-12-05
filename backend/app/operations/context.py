"""Сборка входа расчёта из строк базы (или из тех же словарей в тестах)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import Connection, select

from ..finance import service as finance
from ..window import service as window
from ..corridors.models import navigation_records, sources
from .domain import (
    Booking,
    CalcInput,
    DepthPeriod,
    DraftRestriction,
    Event,
    Leg,
    Parameters,
    PlanStep,
    Segment,
    Shipment,
    Vessel,
)
from .forecast import ForecastRequest, SeriesPiece, SyntheticForecastProvider, SyntheticSeries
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

LOCAL_TZ = timezone(timedelta(hours=9))  # Якутск
DECISION_HOUR = 6

PARAM_FIELDS = {
    "keel_clearance": "keel_clearance_cm",
    "transship_rate": "transship_rate_t_day",
    "transship_cost": "transship_cost_rub_t",
    "stale_after": "stale_after_days",
    "forecast_horizon": "forecast_horizon_days",
}


def decision_moment(as_of: date) -> datetime:
    """Срез «на дату» — 06:00 по Якутску, время ежедневного выпуска прогноза."""
    return datetime.combine(as_of, time(DECISION_HOUR), LOCAL_TZ)


@dataclass
class CorridorContext:
    corridor_id: str
    nodes: list[dict]
    legs: dict[str, Leg]
    leg_rows: list[dict]
    segments: dict[str, Segment]
    vessels: dict[str, Vessel]
    bookings: list[dict]
    parameters: Parameters
    parameter_rows: list[dict]
    shipments: dict[str, Shipment]
    shipment_rows: dict[str, dict]
    provider: SyntheticForecastProvider

    def calc_input(self, shipment_id: str, as_of: date) -> CalcInput:
        decision_at = decision_moment(as_of)
        shipment = self.shipments[shipment_id]
        seg_ids = {
            seg
            for step in shipment.plan
            for seg in self.legs[step.leg_id].segment_ids
            if self.legs[step.leg_id].depth_checked
        }
        forecasts = {
            seg: self.provider.get(
                ForecastRequest(self.corridor_id, seg, decision_at, self.parameters.forecast_horizon_days)
            )
            for seg in sorted(seg_ids)
        }
        cats = {sid: s.category for sid, s in self.shipments.items()}
        bookings = tuple(
            Booking(b["vessel_id"], b["shipment_id"], b["starts_on"], b["ends_on"], cats.get(b["shipment_id"]))
            for b in self.bookings
        )
        meta = {sid: (s.cargo, s.category) for sid, s in self.shipments.items()}
        # Региональные сигналы агрегатора окна для речных плеч у соответствующего гидропоста:
        # модель воды, а при ICE_EXPERIMENT_ENABLED=true с 15.08 по 31.10 — вода и лёд.
        stations = {"ust-kuyga": "dzhangky", "yakutsk": "tabaga"}
        signals = {}
        # Для утреннего решения используем последний завершённый день наблюдений.
        observed_on = as_of - timedelta(days=1)
        for leg in self.legs.values():
            if leg.mode != "river" or self.corridor_id != "yana":
                continue
            station = stations.get(leg.from_node) or stations.get(leg.to_node)
            if station and observed_on.year >= 2026:
                try:
                    signals[leg.id] = window.signal(station, observed_on, "until_2025")
                except window.WindowDataError:
                    pass
        return CalcInput(
            self.corridor_id,
            decision_at,
            shipment,
            self.legs,
            self.segments,
            self.vessels,
            bookings,
            forecasts,
            self.parameters,
            meta,
            signals,
            finance.record(self.corridor_id, shipment_id, as_of),
        )


def build_context(
    corridor_id: str,
    *,
    nodes: list[dict],
    legs: list[dict],
    vessel_rows: list[dict],
    booking_rows: list[dict],
    parameter_rows: list[dict],
    shipment_rows: list[dict],
    step_rows: list[dict],
    event_rows: list[dict],
    series_rows: list[dict],
    nav_rows: list[dict],
    source_dates: dict[str, date | None],
) -> CorridorContext:
    segments: dict[str, Segment] = {}
    depth: dict[str, list[DepthPeriod]] = {}
    restr: dict[str, list[DraftRestriction]] = {}
    for r in nav_rows:
        known = source_dates.get(r["source_id"])
        if r["kind"] == "planned_channel_depth":
            depth.setdefault(r["segment_id"], []).append(
                DepthPeriod(r["starts_on"], r["ends_on"], r["depth_cm"], known, r["id"])
            )
        elif r["kind"] == "draft_restriction":
            restr.setdefault(r["segment_id"], []).append(
                DraftRestriction(r["starts_on"], r["ends_on"], r["max_draft_cm"], known, r["id"])
            )
    for seg_id in set(depth) | set(restr) | {s for leg in legs for s in leg["catalog_segment_ids"]}:
        segments[seg_id] = Segment(seg_id, tuple(depth.get(seg_id, ())), tuple(restr.get(seg_id, ())))

    leg_objs = {
        r["id"]: Leg(
            r["id"],
            r["name"],
            r["from_node_id"],
            r["to_node_id"],
            r["mode"],
            r["length_km"],
            tuple(r["catalog_segment_ids"]),
            r["depth_checked"],
            r["open_from"],
            r["open_to"],
            r["assumption"],
        )
        for r in legs
    }
    vessel_objs = {
        r["id"]: Vessel(
            r["id"],
            r["name"],
            r["kind"],
            tuple(r["cargo_kinds"]),
            r["capacity_t"],
            r["draft_empty_cm"],
            r["draft_full_cm"],
            r["speed_km_day"],
            r["day_rate_rub"],
            r["rate_rub_t_km"],
            tuple(r["leg_ids"]),
            r["base_node_id"],
            r["assumption"],
        )
        for r in vessel_rows
    }
    params = Parameters(
        **{PARAM_FIELDS[r["key"]]: r["value"] for r in parameter_rows if r["key"] in PARAM_FIELDS}
    )
    params = Parameters(
        keel_clearance_cm=params.keel_clearance_cm,
        transship_rate_t_day=params.transship_rate_t_day,
        transship_cost_rub_t=params.transship_cost_rub_t,
        stale_after_days=int(params.stale_after_days),
        forecast_horizon_days=int(params.forecast_horizon_days),
    )
    steps_by: dict[str, list[dict]] = {}
    for r in sorted(step_rows, key=lambda r: (r["shipment_id"], r["position"])):
        steps_by.setdefault(r["shipment_id"], []).append(r)
    events_by: dict[str, list[dict]] = {}
    for r in event_rows:
        events_by.setdefault(r["shipment_id"], []).append(r)
    ship_objs: dict[str, Shipment] = {}
    for r in shipment_rows:
        ship_objs[r["id"]] = Shipment(
            r["id"],
            r["cargo"],
            r["cargo_group"],
            r["cargo_kind"],
            r["category"],
            r["consignee"],
            r["volume_t"],
            r["origin_node_id"],
            r["destination_node_id"],
            r["due_on"],
            tuple(PlanStep(s["leg_id"], s["vessel_id"], s["depart_on"]) for s in steps_by.get(r["id"], [])),
            tuple(
                Event(
                    e["id"],
                    e["kind"],
                    e["occurred_at"],
                    e["known_at"],
                    e["leg_id"],
                    e["node_id"],
                    e["vessel_id"],
                    e["tonnes"],
                    e["until_on"],
                    e["note"],
                )
                for e in events_by.get(r["id"], [])
            ),
        )
    series = [
        SyntheticSeries(
            corridor_id,
            r["segment_id"],
            r["metric"],
            r["unit"],
            tuple(
                SeriesPiece(
                    date.fromisoformat(p["from"]),
                    date.fromisoformat(p["to"]),
                    date.fromisoformat(p["anchor"]),
                    p["value"],
                    p["slope"],
                )
                for p in r["params"]["pieces"]
            ),
            r["params"]["noise_cm"],
            r["params"]["band_base_cm"],
            r["params"]["band_per_day_cm"],
            frozenset(date.fromisoformat(d) for d in r["params"]["missing_observations"]),
        )
        for r in series_rows
    ]
    return CorridorContext(
        corridor_id,
        sorted(nodes, key=lambda n: n["id"]),
        leg_objs,
        sorted(legs, key=lambda r: r["position"]),
        segments,
        vessel_objs,
        booking_rows,
        params,
        parameter_rows,
        ship_objs,
        {r["id"]: r for r in shipment_rows},
        SyntheticForecastProvider(series, LOCAL_TZ),
    )


def _rows(conn: Connection, table, *where) -> list[dict]:
    stmt = select(table)
    for w in where:
        stmt = stmt.where(w)
    return [dict(r) for r in conn.execute(stmt).mappings().all()]


def load_context(conn: Connection, corridor_id: str) -> CorridorContext | None:
    nodes = _rows(conn, op_nodes, op_nodes.c.corridor_id == corridor_id)
    if not nodes:
        return None
    ship_rows = _rows(conn, shipments, shipments.c.corridor_id == corridor_id)
    ids = [r["id"] for r in ship_rows]
    return build_context(
        corridor_id,
        nodes=nodes,
        legs=_rows(conn, op_legs, op_legs.c.corridor_id == corridor_id),
        vessel_rows=_rows(conn, vessels, vessels.c.corridor_id == corridor_id),
        booking_rows=_rows(conn, vessel_bookings, vessel_bookings.c.corridor_id == corridor_id),
        parameter_rows=_rows(conn, op_parameters, op_parameters.c.corridor_id == corridor_id),
        shipment_rows=ship_rows,
        step_rows=_rows(conn, shipment_plan_steps, shipment_plan_steps.c.shipment_id.in_(ids)),
        event_rows=_rows(conn, shipment_events, shipment_events.c.shipment_id.in_(ids)),
        series_rows=_rows(conn, forecast_series, forecast_series.c.corridor_id == corridor_id),
        nav_rows=_rows(conn, navigation_records, navigation_records.c.corridor_id == corridor_id),
        source_dates={r["id"]: r["document_date"] for r in _rows(conn, sources)},
    )
