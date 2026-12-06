from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

ShipmentStatus = Literal["delayed", "risk", "no_data", "on_track", "delivered"]
ResultStatus = Literal["alternatives", "no_feasible_alternative", "insufficient_data", "not_needed"]


class LatLng(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class NetworkNode(BaseModel):
    id: str
    name: str
    kind: Literal["org", "port", "tr", "dest"]
    lat: float
    lng: float
    catalog_node_id: str | None = Field(description="Узел каталога, если он есть")
    show: bool = Field(description="Показывать на карте")
    label_left: bool
    assumption: bool


class NetworkLeg(BaseModel):
    id: str
    name: str
    mode: Literal["river", "sea", "winter_road", "air"]
    from_node_id: str
    to_node_id: str
    catalog_segment_ids: list[str] = Field(description="Участки каталога, которые покрывает плечо")
    length_km: float | None = Field(description="Длина, км")
    depth_checked: bool = Field(description="Проверяется ли глубина на плече")
    open_from: date | None
    open_to: date | None
    geometry: list[tuple[float, float]] = Field(description="Ломаная [lat, lng] по направлению движения")
    assumption: bool
    note: str


class Network(BaseModel):
    corridor_id: str
    nodes: list[NetworkNode]
    legs: list[NetworkLeg]
    bounds: tuple[tuple[float, float], tuple[float, float]] = Field(description="[[south, west], [north, east]]")


class Stage(BaseModel):
    leg_id: str | None
    label: str
    meta: str
    state: Literal["", "done", "now", "risk"]


class StepOut(BaseModel):
    leg_id: str
    leg_name: str
    vessel_id: str | None
    vessel_name: str | None
    tonnes: float = Field(description="т")
    depart_on: date | None
    arrive_on: date | None
    transship_days: int = Field(description="Дни перевалки перед выходом")
    wait_days: int = Field(description="Дни ожидания перед выходом")
    draft_cm: float | None = Field(description="Осадка при этой загрузке, см")
    depth_margin_cm: float | None = Field(description="Прогнозная глубина минус осадка и запас под килем, см")
    depth_margin_lower_cm: float | None = Field(description="То же по нижней границе прогноза, см")
    limiting_segment_id: str | None
    status: Literal["ok", "blocked", "unknown"]
    reason: str
    cost_rub: float | None = Field(description="₽; null — стоимость неизвестна")
    note: str


class LotOut(BaseModel):
    tonnes: float
    status: Literal["ok", "blocked", "unknown"]
    arrive_on: date | None
    steps: list[StepOut]


class AffectedShipment(BaseModel):
    shipment_id: str
    cargo: str | None
    category: int | None
    vessel_id: str
    shift_days: int = Field(description="На сколько дней сдвигается рейс другой поставки")


class VariantOut(BaseModel):
    id: str
    template: Literal["base", "shift", "split", "vessel"]
    is_base: bool
    title: str
    summary: str
    status: Literal["ok", "blocked", "unknown"]
    actions: list[str]
    resources: list[str]
    why: str
    limits: list[str]
    legs: list[str]
    lots: list[LotOut]
    delivered_by_due_t: float = Field(description="Тонн у получателя к плановому сроку")
    delivered_total_t: float
    delivered_in_navigation_t: float = Field(description="Тонн, которые придут водой в эту навигацию")
    undelivered_t: float = Field(description="Недовоз, т")
    completion_on: date | None = Field(description="Дата завершения; null — проход невозможен или нет данных")
    delay_days: int | None
    cost_rub: float | None = Field(description="Стоимость рейсов, перевалки и простоя, ₽; null — неизвестна")
    cost_known: bool
    min_depth_margin_cm: float | None
    min_depth_margin_lower_cm: float | None
    affected: list[AffectedShipment]
    tags: list[str]


class LotPosition(BaseModel):
    tonnes: float
    state: Literal["waiting", "in_transit"]
    node_id: str | None
    leg_id: str | None
    departed_on: date | None


class UnavailableVessel(BaseModel):
    vessel_id: str
    until: date | None
    note: str


class PositionOut(BaseModel):
    delivered_t: float
    last_known_on: date | None
    stale: bool
    lots: list[LotPosition]
    unavailable_vessels: list[UnavailableVessel]


class FinanceIssue(BaseModel):
    kind: Literal["contract", "payment", "debt"]
    label: str
    expected_on: date | None = Field(description="Когда ожидается подписание / оплата / погашение")
    ready_on: date | None = Field(description="Когда груз будет готов к отгрузке после устранения")


class FinanceOut(BaseModel):
    """Финансовое правило: контракт и оплата → сдвиг отгрузки → проверка срока, навигации и окна по ML."""

    status: Literal["ok", "shift", "blocked"]
    issues: list[FinanceIssue]
    ready_on: date | None
    planned_depart_on: date | None
    shift_days: int | None = Field(description="Ожидаемый сдвиг отгрузки, сут; null — дата готовности неизвестна")
    shifted_depart_on: date | None
    ready_by: date | None = Field(default=None, description="Самая поздняя готовность к отгрузке, при которой поставка успевает к сроку")
    impact: list[str] = Field(description="Что сдвиг значит для поставки; пусто — не влияет")
    reason: str
    note: str
    source: str


class StatusOut(BaseModel):
    status: ShipmentStatus
    reason: str
    problem_leg: str | None
    window_closes_on: date | None = Field(description="Последний день, когда то же судно ещё проходит участок")
    planned_passage_on: date | None
    finance: FinanceOut | None = Field(default=None, description="null — груз уже отгружен или финансовых данных нет")


class ShipmentSummary(BaseModel):
    id: str
    corridor_id: str
    as_of: date
    cargo: str
    cargo_group: str
    category: int = Field(ge=1, le=3, description="Категория приоритета: 1 — высший")
    consignee: str
    volume_t: float = Field(description="Плановый объём, т")
    origin_id: str
    destination_id: str
    destination_name: str
    due_on: date
    status: ShipmentStatus
    status_reason: str
    status_cause: Literal["finance"] | None = None
    finance: FinanceOut | None = None
    completion_on: date | None = Field(description="Прогноз завершения по исходному плану")
    problem_leg_id: str | None
    window_closes_on: date | None
    planned_passage_on: date | None
    plan_legs: list[str]
    transport: str
    mode: str
    position: LatLng | None
    last_known_on: date | None
    delivered_t: float


class ShipmentDetail(ShipmentSummary):
    stages: list[Stage]
    position_detail: PositionOut
    base_plan: VariantOut
    note: str


class ForecastPointOut(BaseModel):
    date: date
    value: float | None
    lower: float | None
    upper: float | None
    observed: bool = Field(description="true — измерение до даты выпуска, false — прогноз")


class ForecastOut(BaseModel):
    """Контракт ForecastProvider: то же отдаст модель ML-команды."""

    corridor_id: str
    segment_id: str
    metric: str = Field(description="available_depth — доступная глубина судового хода; water_level — уровень на посту")
    unit: str
    issued_at: datetime | None
    source: str
    version: str
    availability: Literal["ok", "no_data", "needs_mapping"]
    reason: str
    points: list[ForecastPointOut]

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "corridor_id": "yana",
                    "segment_id": "yana-bar",
                    "metric": "available_depth",
                    "unit": "cm",
                    "issued_at": "2026-08-05T06:00:00+09:00",
                    "source": "northway-synthetic",
                    "version": "synthetic-0.1",
                    "availability": "ok",
                    "reason": "",
                    "points": [{"date": "2026-08-06", "value": 313.3, "lower": 308.7, "upper": 317.9, "observed": False}],
                },
                {
                    "corridor_id": "yana",
                    "segment_id": "lower-lena",
                    "metric": "available_depth",
                    "unit": "cm",
                    "issued_at": None,
                    "source": "northway-synthetic",
                    "version": "synthetic-0.1",
                    "availability": "no_data",
                    "reason": "Для участка lower-lena нет ни измерений, ни прогноза",
                    "points": [],
                },
            ]
        }
    }


class RiskHorizon(BaseModel):
    horizon_days: int
    probability: float


class RouteRiskSignal(BaseModel):
    point_id: str
    name: str
    as_of: date
    level: str
    model_version: str
    horizons: list[RiskHorizon]
    mode: Literal["water_only", "water_and_ice"] = Field(
        default="water_only", description="water_only — только модель воды; water_and_ice — агрегатор воды и льда")
    cause: Literal["water", "ice", "water_and_ice"] | None = Field(default=None, description="Причина сигнала; null — норма")


class ShipmentForecast(BaseModel):
    low_water_signals: list[RouteRiskSignal]
    shipment_id: str
    as_of: date
    leg_id: str | None = Field(description="Лимитирующее плечо; null — на маршруте нет проверяемых участков")
    leg_name: str | None
    draft_cm: float | None = Field(description="Осадка судна исходного плана на этом плече, см")
    threshold_cm: float | None = Field(description="Осадка плюс запас под килем, см")
    planned_passage_on: date | None
    window_closes_on: date | None
    segments: list[ForecastOut]


class CalculationRequest(BaseModel):
    shipment_id: str = Field(examples=["NH-014"])
    as_of: date = Field(examples=["2026-08-05"], description="Дата решения; срез на 06:00 по Якутску")


class RejectedOption(BaseModel):
    template: str
    title: str
    reason: str


class CalculationOut(BaseModel):
    id: str
    corridor_id: str
    shipment_id: str
    as_of: date
    decision_at: datetime
    algorithm_version: str
    input_hash: str = Field(description="SHA-256 снимка входных данных")
    created_at: datetime
    result_status: ResultStatus = Field(
        description=(
            "alternatives — есть варианты лучше исходного; no_feasible_alternative — проверили все варианты, "
            "ни один не лучше; insufficient_data — не хватает данных для расчёта; not_needed — корректировка не нужна"
        )
    )
    reason: str
    ranking_rule: str
    tradeoff: str | None
    shipment_status: StatusOut
    position: PositionOut
    variants: list[VariantOut]
    rejected: list[RejectedOption]


class ScenarioCreate(BaseModel):
    calculation_id: str
    variant_id: str = Field(examples=["shift-2026-08-06"])


class ScenarioOut(BaseModel):
    can_delete: bool
    id: str
    calculation_id: str
    variant_id: str
    shipment_id: str
    as_of: date
    name: str
    created_at: datetime
