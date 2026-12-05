"""Доменные объекты расчёта. Не зависят от базы данных и HTTP: их можно собрать вручную в тесте."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

Mode = Literal["river", "sea", "winter_road", "air"]


@dataclass(frozen=True)
class DepthPeriod:
    """Плановая глубина из каталога. known_on — дата документа, с которой значение доступно."""

    starts_on: date
    ends_on: date | None
    depth_cm: int
    known_on: date | None
    record_id: str


@dataclass(frozen=True)
class DraftRestriction:
    starts_on: date
    ends_on: date | None
    max_draft_cm: int | None
    known_on: date | None
    record_id: str


@dataclass(frozen=True)
class Segment:
    id: str
    planned_depths: tuple[DepthPeriod, ...] = ()
    restrictions: tuple[DraftRestriction, ...] = ()


@dataclass(frozen=True)
class Leg:
    id: str
    name: str
    from_node: str
    to_node: str
    mode: Mode
    length_km: float | None
    segment_ids: tuple[str, ...]
    depth_checked: bool
    open_from: date | None
    open_to: date | None
    assumption: bool = False


@dataclass(frozen=True)
class Vessel:
    id: str
    name: str
    kind: str
    cargo_kinds: tuple[str, ...]
    capacity_t: float
    draft_empty_cm: float | None
    draft_full_cm: float | None
    speed_km_day: float
    day_rate_rub: float | None
    rate_rub_t_km: float | None
    legs: tuple[str, ...]
    base_node: str | None
    assumption: bool = True

    def draft_cm(self, tonnes: float) -> float | None:
        """Осадка линейно зависит от загрузки: допущение демо."""
        if self.draft_empty_cm is None or self.draft_full_cm is None:
            return None
        share = min(max(tonnes / self.capacity_t, 0.0), 1.0)
        return self.draft_empty_cm + (self.draft_full_cm - self.draft_empty_cm) * share

    def max_load_for_draft(self, draft_cm: float) -> float:
        if self.draft_empty_cm is None or self.draft_full_cm is None:
            return self.capacity_t
        if draft_cm <= self.draft_empty_cm:
            return 0.0
        share = (draft_cm - self.draft_empty_cm) / (self.draft_full_cm - self.draft_empty_cm)
        return min(self.capacity_t, self.capacity_t * share)


@dataclass(frozen=True)
class Booking:
    vessel_id: str
    shipment_id: str
    starts_on: date
    ends_on: date
    category: int | None = None


@dataclass(frozen=True)
class Unavailability:
    vessel_id: str
    starts_on: date
    ends_on: date | None
    note: str


@dataclass(frozen=True)
class PlanStep:
    leg_id: str
    vessel_id: str | None
    depart_on: date | None


@dataclass(frozen=True)
class Event:
    id: str
    kind: Literal["departed", "arrived", "position", "vessel_unavailable"]
    occurred_at: datetime
    known_at: datetime
    leg_id: str | None = None
    node_id: str | None = None
    vessel_id: str | None = None
    tonnes: float | None = None
    until: date | None = None
    note: str = ""


@dataclass(frozen=True)
class Shipment:
    id: str
    cargo: str
    cargo_group: str
    cargo_kind: str
    category: int
    consignee: str
    volume_t: float
    origin: str
    destination: str
    due_on: date
    plan: tuple[PlanStep, ...]
    events: tuple[Event, ...]


@dataclass(frozen=True)
class Parameters:
    keel_clearance_cm: float = 10
    transship_rate_t_day: float = 1600
    transship_cost_rub_t: float = 1500
    stale_after_days: int = 7
    forecast_horizon_days: int = 60


@dataclass(frozen=True)
class ForecastPoint:
    on: date
    value: float | None
    lower: float | None
    upper: float | None
    observed: bool


@dataclass(frozen=True)
class Forecast:
    """Ответ ForecastProvider. availability: ok | no_data | needs_mapping."""

    corridor_id: str
    segment_id: str
    metric: str
    unit: str
    issued_at: datetime | None
    source: str
    version: str
    availability: Literal["ok", "no_data", "needs_mapping"]
    points: tuple[ForecastPoint, ...] = ()
    reason: str = ""

    def depth_on(self, on: date) -> ForecastPoint | None:
        if self.availability != "ok":
            return None
        for point in self.points:
            if point.on == on:
                return point
        return None


@dataclass(frozen=True)
class CalcInput:
    """Срез исполнения на дату решения и всё, что нужно расчёту."""

    corridor_id: str
    decision_at: datetime
    shipment: Shipment
    legs: dict[str, Leg]
    segments: dict[str, Segment]
    vessels: dict[str, Vessel]
    bookings: tuple[Booking, ...]
    forecasts: dict[str, Forecast]
    parameters: Parameters
    shipments_meta: dict[str, tuple[str, int]] = field(default_factory=dict)

    # Сигналы агрегатора окна (app/window) по речным плечам: вода, а при включённом флаге — вода и лёд.
    low_water_signals: dict[str, dict] = field(default_factory=dict)
    # Финансовый статус поставки на дату решения (app/finance); None — данных нет.
    finance: dict | None = None

    @property
    def as_of(self) -> date:
        return self.decision_at.date()
