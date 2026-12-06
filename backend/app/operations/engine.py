"""Чистая функция расчёта: восстановление положения груза, исходный план и перебор корректировок.

Функция не обращается к базе и часам: всё приходит в CalcInput, поэтому на тех же входах
результат совпадает до числа.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import date, timedelta

from ..finance import service as finance_rule
from .domain import CalcInput, Leg, Unavailability, Vessel

ALGORITHM_VERSION = "northway-calc-1.3"
MAX_SHIFT_VARIANTS = 2
MAX_TRIPS = 4

RANKING_RULE = (
    "Сначала варианты, в которых проход возможен. Затем больше тонн к плановому сроку, "
    "меньше недовоза. При сигнале ML предпочтителен более ранний проход проблемного плеча, затем более раннее завершение. Варианты с известной стоимостью идут "
    "раньше неизвестной, затем дешевле. При равенстве меньше затронутых поставок, затем по id."
)


def fmt_day(day: date | None) -> str:
    return day.strftime("%d.%m") if day else "—"


def fmt_t(tonnes: float) -> str:
    return f"{round(tonnes):,}".replace(",", " ") + " т"


# ---------- положение груза ----------


@dataclass
class Lot:
    tonnes: float
    node: str | None  # где ждёт
    transit_leg: str | None  # на каком участке в пути
    departed_on: date | None
    delivered: bool = False
    plan_index: int = 0  # с какого шага плана продолжается движение


@dataclass
class Position:
    lots: list[Lot]
    delivered_t: float
    last_known_on: date | None
    unavailable: list[Unavailability]
    stale: bool
    done_steps: set[int]
    current_step: int | None


def reconstruct(inp: CalcInput) -> Position:
    s = inp.shipment
    known = sorted(
        (e for e in s.events if e.known_at <= inp.decision_at),
        key=lambda e: (e.occurred_at, e.id),
    )
    waiting: dict[str, float] = {s.origin: s.volume_t}
    transit: dict[str, tuple[float, date]] = {}
    delivered = 0.0
    unavailable: list[Unavailability] = []
    last_known = None
    departed_legs: set[str] = set()
    arrived_legs: set[str] = set()
    for e in known:
        last_known = max(last_known, e.known_at.date()) if last_known else e.known_at.date()
        if e.kind == "vessel_unavailable" and e.vessel_id:
            unavailable.append(
                Unavailability(e.vessel_id, e.occurred_at.date(), e.until, e.note)
            )
            continue
        if e.kind not in ("departed", "arrived") or not e.leg_id:
            continue
        leg = inp.legs[e.leg_id]
        t = e.tonnes or 0.0
        if e.kind == "departed":
            waiting[leg.from_node] = waiting.get(leg.from_node, 0.0) - t
            prev = transit.get(leg.id, (0.0, e.occurred_at.date()))
            transit[leg.id] = (prev[0] + t, e.occurred_at.date())
            departed_legs.add(leg.id)
        else:
            prev = transit.get(leg.id, (0.0, e.occurred_at.date()))
            transit[leg.id] = (prev[0] - t, prev[1])
            arrived_legs.add(leg.id)
            if leg.to_node == s.destination:
                delivered += t
            else:
                waiting[leg.to_node] = waiting.get(leg.to_node, 0.0) + t

    plan_legs = [step.leg_id for step in s.plan]
    lots: list[Lot] = []
    for node, t in waiting.items():
        if t > 0.5:
            idx = next(
                (i for i, lid in enumerate(plan_legs) if inp.legs[lid].from_node == node),
                len(plan_legs),
            )
            lots.append(Lot(t, node, None, None, plan_index=idx))
    for leg_id, (t, dep) in transit.items():
        if t > 0.5:
            idx = plan_legs.index(leg_id) if leg_id in plan_legs else len(plan_legs)
            lots.append(Lot(t, None, leg_id, dep, plan_index=idx))
    lots.sort(key=lambda lot: lot.plan_index)

    done = {
        i
        for i, lid in enumerate(plan_legs)
        if lid in arrived_legs and not any(lot.plan_index <= i for lot in lots)
    }
    in_transit_steps = [lot.plan_index for lot in lots if lot.transit_leg]
    current = min(in_transit_steps) if in_transit_steps else None
    in_motion = any(lot.transit_leg for lot in lots)
    stale = bool(
        last_known
        and in_motion
        and (inp.as_of - last_known).days > inp.parameters.stale_after_days
    )
    return Position(lots, delivered, last_known, unavailable, stale, done, current)


# ---------- моделирование цепочки шагов ----------


@dataclass
class StepSpec:
    leg_id: str
    vessel_id: str | None
    tonnes: float
    not_before: date | None = None
    note: str = ""


@dataclass
class StepResult:
    leg_id: str
    vessel_id: str | None
    tonnes: float
    depart_on: date | None = None
    arrive_on: date | None = None
    transship_days: int = 0
    wait_days: int = 0
    draft_cm: float | None = None
    margin_cm: float | None = None
    lower_margin_cm: float | None = None
    limiting: str | None = None
    status: str = "ok"  # ok | blocked | unknown
    kind: str = ""  # depth | window | vessel | data
    reason: str = ""
    cost_rub: float | None = 0.0
    note: str = ""


@dataclass
class Affected:
    shipment_id: str
    vessel_id: str
    shift_days: int


@dataclass
class ChainResult:
    steps: list[StepResult]
    status: str
    arrive_on: date | None
    cost_rub: float | None
    reason: str = ""
    kind: str = ""
    affected: list[Affected] = field(default_factory=list)


class Sim:
    def __init__(self, inp: CalcInput, position: Position):
        self.inp = inp
        self.p = inp.parameters
        self.unavailable = position.unavailable
        self.cargo_ready_on = inp.as_of
        self.finance_blocked = False

    # окно навигации: допущение по участку ∩ плановые периоды каталога, известные на дату решения
    def window_end(self, leg: Leg) -> date | None:
        ends = [leg.open_to] if leg.open_to else []
        for seg_id in leg.segment_ids:
            seg = self.inp.segments.get(seg_id)
            if not seg:
                continue
            known = [
                p.ends_on
                for p in seg.planned_depths
                if p.ends_on and (p.known_on is None or p.known_on <= self.inp.as_of)
            ]
            if known:
                ends.append(max(known))
        return min(ends) if ends else None

    def duration(self, leg: Leg, vessel: Vessel) -> int | None:
        if leg.length_km is None:
            return None
        return max(1, math.ceil(leg.length_km / vessel.speed_km_day))

    def transship_days(self, tonnes: float) -> int:
        return max(1, math.ceil(tonnes / self.p.transship_rate_t_day))

    def check_depth(self, leg: Leg, vessel: Vessel, tonnes: float, start: date, end: date, r: StepResult) -> None:
        draft = vessel.draft_cm(tonnes)
        r.draft_cm = round(draft, 1) if draft is not None else None
        if not leg.depth_checked:
            return
        if draft is None:
            r.status, r.kind, r.reason = "unknown", "data", f"Нет зависимости осадки от загрузки для «{vessel.name}»"
            return
        need = draft + self.p.keel_clearance_cm
        min_margin = r.margin_cm
        min_lower = r.lower_margin_cm
        for seg_id in leg.segment_ids:
            seg = self.inp.segments.get(seg_id)
            for rest in seg.restrictions if seg else ():
                if rest.known_on and rest.known_on > self.inp.as_of:
                    continue
                if rest.starts_on <= end and (rest.ends_on is None or rest.ends_on >= start):
                    if rest.max_draft_cm is None:
                        r.status, r.kind = "unknown", "data"
                        r.reason = f"На участке {seg_id} действует ограничение по осадке, предел не опубликован"
                        return
                    if draft > rest.max_draft_cm:
                        r.status, r.kind = "blocked", "depth"
                        r.reason = f"Осадка {round(draft)} см больше предела {rest.max_draft_cm} см на {seg_id}"
                        return
            fc = self.inp.forecasts.get(seg_id)
            if fc is None or fc.availability != "ok":
                r.status, r.kind = "unknown", "data"
                r.reason = (fc.reason if fc else "") or f"Нет прогноза глубины для участка {seg_id}"
                return
            day = start
            while day <= end:
                point = fc.depth_on(day)
                if point is None or point.value is None:
                    r.status, r.kind = "unknown", "data"
                    r.reason = f"Прогноз для {seg_id} не покрывает {fmt_day(day)}"
                    return
                margin = point.value - need
                lower = (point.lower if point.lower is not None else point.value) - need
                if min_margin is None or margin < min_margin:
                    min_margin, r.limiting = margin, seg_id
                    if margin < 0:
                        r.status, r.kind = "blocked", "depth"
                        r.reason = (
                            f"{fmt_day(day)} прогнозная глубина {round(point.value)} см, а нужно не меньше "
                            f"{round(need)} см (осадка {round(draft)} + запас {round(self.p.keel_clearance_cm)})"
                        )
                if min_lower is None or lower < min_lower:
                    min_lower = lower
                day += timedelta(days=1)
        r.margin_cm = round(min_margin, 1) if min_margin is not None else None
        r.lower_margin_cm = round(min_lower, 1) if min_lower is not None else None

    def run(
        self,
        specs: list[StepSpec],
        ready_on: date,
        prev_vessel: str | None,
        holding: bool = False,
        busy: dict[str, list[tuple[date, date]]] | None = None,
    ) -> ChainResult:
        busy = busy if busy is not None else {}
        steps: list[StepResult] = []
        cost: float | None = 0.0
        affected: list[Affected] = []
        ready = ready_on
        shipment = self.inp.shipment
        for i, spec in enumerate(specs):
            leg = self.inp.legs[spec.leg_id]
            r = StepResult(spec.leg_id, spec.vessel_id, spec.tonnes, note=spec.note)
            steps.append(r)
            vessel = self.inp.vessels.get(spec.vessel_id or "")
            if vessel is None:
                r.status, r.kind, r.reason = "unknown", "data", f"Нет данных о судне на участке «{leg.name}»"
                return ChainResult(steps, "unknown", None, None, r.reason, r.kind, affected)
            if shipment.cargo_kind not in vessel.cargo_kinds or leg.id not in vessel.legs:
                r.status, r.kind = "blocked", "vessel"
                r.reason = f"«{vessel.name}» не работает на участке «{leg.name}» с этим грузом"
                return ChainResult(steps, "blocked", None, None, r.reason, r.kind, affected)
            trips = max(1, math.ceil((spec.tonnes - 0.5) / vessel.capacity_t))
            if trips > MAX_TRIPS:
                r.status, r.kind = "blocked", "vessel"
                r.reason = f"{fmt_t(spec.tonnes)} — это {trips} рейсов «{vessel.name}», перебор ограничен {MAX_TRIPS}"
                return ChainResult(steps, "blocked", None, None, r.reason, r.kind, affected)
            start = ready
            if prev_vessel and prev_vessel != vessel.id:
                r.transship_days = self.transship_days(spec.tonnes)
                start = ready + timedelta(days=r.transship_days)
                cost = None if cost is None else cost + spec.tonnes * self.p.transship_cost_rub_t
            depart = max(d for d in (start, spec.not_before, leg.open_from) if d is not None)
            end_window = self.window_end(leg)
            dur = self.duration(leg, vessel)
            if dur is None:
                r.status, r.kind, r.reason = "unknown", "data", f"Неизвестна длина участка «{leg.name}»"
                return ChainResult(steps, "unknown", None, None, r.reason, r.kind, affected)
            # занятость флота: свои рейсы этого расчёта и бронирования других поставок
            span = dur * (2 * trips - 1)  # рейсы с возвратом порожнём
            while True:
                arrive = depart + timedelta(days=span)
                outages = [u for u in self.unavailable if u.vessel_id == vessel.id and u.starts_on <= arrive
                           and (u.ends_on is None or u.ends_on >= depart)]
                if outages:
                    outage = max(outages, key=lambda u: u.ends_on or date.max)
                    if outage.ends_on is None or (end_window and outage.ends_on >= end_window):
                        r.status, r.kind, r.reason = "blocked", "vessel", f"«{vessel.name}» недоступно: {outage.note}"
                        return ChainResult(steps, r.status, None, None, r.reason, r.kind, affected)
                    depart = outage.ends_on + timedelta(days=1)
                    continue
                clashes = [b for b in self.inp.bookings if b.vessel_id == vessel.id
                           and b.shipment_id != shipment.id and b.starts_on <= arrive and b.ends_on >= depart]
                occupied = [end for start, end in busy.get(vessel.id, []) if start < arrive and end > depart]
                occupied.extend(b.ends_on for b in clashes if b.category is None or shipment.category >= b.category)
                if occupied:
                    depart = max(occupied) + timedelta(days=1)
                    continue
                affected.extend(Affected(b.shipment_id, vessel.id, (arrive - b.starts_on).days + 1) for b in clashes)
                break
            r.depart_on, r.arrive_on = depart, arrive
            if trips > 1:
                r.note = (r.note + "; " if r.note else "") + f"{trips} рейса"
            r.wait_days = max(0, (depart - start).days)
            if end_window and arrive > end_window:
                r.status, r.kind = "blocked", "window"
                r.reason = f"Окно навигации на участке «{leg.name}» закрывается {fmt_day(end_window)}, прибытие {fmt_day(arrive)}"
                return ChainResult(steps, "blocked", None, None, r.reason, r.kind, affected)
            for j in range(trips):
                load = min(vessel.capacity_t, spec.tonnes - j * vessel.capacity_t)
                trip_start = depart + timedelta(days=2 * dur * j)
                self.check_depth(leg, vessel, load, trip_start, trip_start + timedelta(days=dur), r)
                if r.status != "ok":
                    break
            busy.setdefault(vessel.id, []).append((depart, arrive))
            # стоимость
            if vessel.day_rate_rub is not None:
                days = (arrive - depart).days
                if i == 0 and holding:
                    days += max(0, (depart - self.inp.as_of).days)
                r.cost_rub = vessel.day_rate_rub * days
            elif vessel.rate_rub_t_km is not None and leg.length_km is not None:
                r.cost_rub = vessel.rate_rub_t_km * spec.tonnes * leg.length_km
            else:
                r.cost_rub = None
            cost = None if cost is None or r.cost_rub is None else cost + r.cost_rub
            if r.status != "ok":
                return ChainResult(steps, r.status, None, None, r.reason, r.kind, affected)
            ready = arrive
            prev_vessel = vessel.id
        return ChainResult(steps, "ok", ready, cost, affected=affected)

# ---------- план партии ----------


@dataclass
class LotPlan:
    lot: Lot
    chain: ChainResult
    ready_on: date
    specs: list[StepSpec]


def lot_start(inp: CalcInput, sim: Sim, lot: Lot) -> tuple[date, str | None, bool, list[StepSpec], StepResult | None]:
    """Откуда и когда партия продолжает движение: дата готовности, судно на борту, шаги плана."""
    plan = inp.shipment.plan
    if lot.transit_leg:
        step = plan[lot.plan_index]
        leg = inp.legs[step.leg_id]
        vessel = inp.vessels.get(step.vessel_id or "")
        dur = sim.duration(leg, vessel) if vessel else None
        arrival = (lot.departed_on + timedelta(days=dur)) if (dur and lot.departed_on) else None
        current = StepResult(leg.id, step.vessel_id, lot.tonnes, lot.departed_on, arrival, note="в пути")
        if arrival is None:
            current.status, current.kind, current.reason = "unknown", "data", "Нельзя оценить прибытие текущего рейса"
        rest = plan[lot.plan_index + 1 :]
        ready = max(arrival or inp.as_of, inp.as_of)
        specs = [StepSpec(p.leg_id, p.vessel_id, lot.tonnes, p.depart_on) for p in rest]
        return ready, step.vessel_id, False, specs, current
    rest = plan[lot.plan_index :]
    prev = plan[lot.plan_index - 1].vessel_id if lot.plan_index > 0 else None
    holding = bool(rest and prev and rest[0].vessel_id == prev)
    specs = [StepSpec(p.leg_id, p.vessel_id, lot.tonnes, p.depart_on) for p in rest]
    return sim.cargo_ready_on, prev, holding, specs, None


def plan_lot(inp: CalcInput, sim: Sim, lot: Lot, override: list[StepSpec] | None = None) -> LotPlan:
    ready, prev, holding, specs, current = lot_start(inp, sim, lot)
    specs = override if override is not None else specs
    if sim.finance_blocked:
        reason = "Дата готовности груза к отгрузке неизвестна"
        return LotPlan(lot, ChainResult([], "unknown", None, None, reason, "finance"), ready, specs)
    if current and current.status != "ok":
        chain = ChainResult([current], "unknown", None, None, current.reason, current.kind)
        return LotPlan(lot, chain, ready, specs)
    chain = sim.run(specs, ready, prev, holding)
    if current:
        chain.steps.insert(0, current)
    if not specs and chain.status == "ok":
        chain.arrive_on = ready
    return LotPlan(lot, chain, ready, specs)


# ---------- варианты ----------


@dataclass
class Variant:
    id: str
    template: str
    title: str
    summary: str
    lots: list[LotPlan]
    actions: list[str] = field(default_factory=list)
    resources: list[str] = field(default_factory=list)
    limits: list[str] = field(default_factory=list)
    why: str = ""

    @property
    def status(self) -> str:
        statuses = {lp.chain.status for lp in self.lots}
        if "unknown" in statuses:
            return "unknown"
        return "blocked" if "blocked" in statuses else "ok"

    def tonnes_by(self, inp: CalcInput, day: date, delivered: float) -> float:
        total = delivered
        for lp in self.lots:
            if lp.chain.status == "ok" and lp.chain.arrive_on and lp.chain.arrive_on <= day:
                total += lp.lot.tonnes
        return total

    def completion(self) -> date | None:
        if self.status != "ok" or not self.lots:
            return None
        return max(lp.chain.arrive_on for lp in self.lots if lp.chain.arrive_on)

    def cost(self) -> float | None:
        total = 0.0
        for lp in self.lots:
            if lp.chain.cost_rub is None:
                return None
            total += lp.chain.cost_rub
        return total

    def affected(self) -> list[Affected]:
        return [a for lp in self.lots for a in lp.chain.affected]

    def min_margin(self) -> tuple[float | None, float | None]:
        m = [s.margin_cm for lp in self.lots for s in lp.chain.steps if s.margin_cm is not None]
        lo = [s.lower_margin_cm for lp in self.lots for s in lp.chain.steps if s.lower_margin_cm is not None]
        return (min(m) if m else None, min(lo) if lo else None)

    def problem(self) -> StepResult | None:
        for lp in self.lots:
            for s in lp.chain.steps:
                if s.status != "ok":
                    return s
        return None


def first_problem_index(lp: LotPlan) -> int | None:
    offset = 1 if lp.chain.steps and lp.chain.steps[0].note == "в пути" else 0
    for i, s in enumerate(lp.chain.steps):
        if s.status != "ok":
            return i - offset
    return None


def shift_variants(inp: CalcInput, sim: Sim, base: Variant, lot_idx: int, delivered: float) -> tuple[list[Variant], list[dict]]:
    lp = base.lots[lot_idx]
    lot = lp.lot
    rejected: list[dict] = []
    if lot.transit_leg or not lp.specs:
        return [], rejected
    first = lp.specs[0]
    leg = inp.legs[first.leg_id]
    planned = first.not_before
    earliest = max(d for d in (inp.as_of + timedelta(days=1), leg.open_from) if d)
    latest = min(
        d
        for d in (sim.window_end(leg), inp.as_of + timedelta(days=inp.parameters.forecast_horizon_days))
        if d
    )
    feasible: list[date] = []
    day = earliest
    while day <= latest:
        specs = [replace(first, not_before=day)] + lp.specs[1:]
        plan = plan_lot(inp, sim, lot, override=[replace(s) for s in specs])
        if plan.chain.status == "ok" and plan.chain.steps[0].depart_on == day:
            feasible.append(day)
        day += timedelta(days=1)
    intervals: list[date] = []
    for d in feasible:
        if not intervals or (d - timedelta(days=1)) not in feasible:
            intervals.append(d)
    out: list[Variant] = []
    for start in intervals:
        if planned and start == planned:
            continue
        if len(out) >= MAX_SHIFT_VARIANTS:
            break
        specs = [replace(first, not_before=start)] + lp.specs[1:]
        plan = plan_lot(inp, sim, lot, override=specs)
        lots = list(base.lots)
        lots[lot_idx] = plan
        early = planned is None or start < planned
        title = "Ранняя отправка" if early else "Перенос выхода"
        node = inp.legs[first.leg_id].from_node
        v = Variant(
            f"shift-{start.isoformat()}",
            "shift",
            title,
            f"Выход {fmt_day(start)} вместо {fmt_day(planned)}, тем же судном и тем же маршрутом",
            lots,
            actions=[f"Перенести выход из узла {node} на {fmt_day(start)}"],
            why=(
                "Проход лимитирующего участка выполняется, пока прогнозная глубина выше осадки с запасом."
                if early
                else "Выход сдвигается к дате, когда прогнозная глубина снова позволяет пройти."
            ),
        )
        out.append(v)
    if not feasible:
        rejected.append(
            {
                "template": "shift",
                "title": "Сдвиг даты выхода",
                "reason": f"Проверены даты выхода {fmt_day(earliest)}–{fmt_day(latest)}: ни при одной проход невозможен",
            }
        )
    return out, rejected


def split_variants(inp: CalcInput, sim: Sim, base: Variant, lot_idx: int) -> tuple[list[Variant], list[dict]]:
    """Недогруз основного судна и перевалка остатка на вспомогательное перед лимитирующим участком."""
    lp = base.lots[lot_idx]
    k = first_problem_index(lp)
    rejected: list[dict] = []
    if k is None or k < 0 or k >= len(lp.specs):
        return [], rejected
    blocked = lp.chain.steps[k + (1 if lp.chain.steps[0].note == "в пути" else 0)]
    if blocked.kind != "depth":
        return [], rejected
    spec = lp.specs[k]
    leg = inp.legs[spec.leg_id]
    main = inp.vessels.get(spec.vessel_id or "")
    if main is None:
        return [], rejected
    helpers = [
        v
        for v in sorted(inp.vessels.values(), key=lambda v: v.id)
        if v.id != main.id
        and leg.id in v.legs
        and inp.shipment.cargo_kind in v.cargo_kinds
        and v.base_node == leg.from_node
        and v.draft_full_cm is not None
    ]
    if not helpers:
        rejected.append(
            {"template": "split", "title": "Недогруз и перевалка", "reason": f"На участке «{leg.name}» нет вспомогательных судов для этого груза"}
        )
        return [], rejected
    # прогон до узла перед лимитирующим участком
    ready, prev, holding, _, current = lot_start(inp, sim, lp.lot)
    prefix = sim.run([replace(s) for s in lp.specs[:k]], ready, prev, holding)
    if prefix.status != "ok":
        return [], rejected
    at_node = prefix.arrive_on or ready
    prev_vessel = lp.specs[k - 1].vessel_id if k > 0 else prev
    out: list[Variant] = []
    for helper in helpers:
        # безопасная осадка: по нижней границе прогноза на дни прохода
        dur = sim.duration(leg, main) or 1
        start = at_node + timedelta(days=sim.transship_days(lp.lot.tonnes * 0.3))
        safe = None
        for seg_id in leg.segment_ids:
            fc = inp.forecasts.get(seg_id)
            for off in range(0, dur + 1):
                point = fc.depth_on(start + timedelta(days=off)) if fc else None
                if point is None:
                    safe = None
                    break
                low = point.lower if point.lower is not None else point.value
                safe = low if safe is None else min(safe, low)
            if safe is None:
                break
        if safe is None:
            continue
        load = math.floor(main.max_load_for_draft(safe - inp.parameters.keel_clearance_cm) / 10) * 10
        rest = lp.lot.tonnes - load
        if load <= 0:
            rejected.append({"template": "split", "title": f"Недогруз + {helper.name}", "reason": f"Даже порожнее судно «{main.name}» не проходит «{leg.name}»"})
            continue
        if rest <= 0:
            continue
        if rest > helper.capacity_t:
            rejected.append(
                {"template": "split", "title": f"Недогруз + {helper.name}", "reason": f"Остаток {fmt_t(rest)} больше вместимости «{helper.name}» ({fmt_t(helper.capacity_t)})"}
            )
            continue
        busy: dict[str, list[tuple[date, date]]] = {}
        helper_chain = sim.run([StepSpec(leg.id, helper.id, rest)], at_node, prev_vessel, busy=busy)
        transfer = sim.transship_days(rest)
        main_chain = sim.run(
            [StepSpec(leg.id, main.id, load, at_node + timedelta(days=transfer))],
            at_node,
            None,
            busy=busy,
        )
        if helper_chain.status != "ok" or main_chain.status != "ok":
            bad = helper_chain if helper_chain.status != "ok" else main_chain
            rejected.append({"template": "split", "title": f"Недогруз + {helper.name}", "reason": bad.reason})
            continue
        join = max(helper_chain.arrive_on, main_chain.arrive_on)
        suffix_specs = [replace(s) for s in lp.specs[k + 1 :]]
        suffix = sim.run(suffix_specs, join, main.id if suffix_specs and suffix_specs[0].vessel_id == main.id else "mixed", busy=busy)
        steps = ([current] if current else []) + prefix.steps + main_chain.steps + helper_chain.steps + suffix.steps
        costs = [prefix.cost_rub, main_chain.cost_rub, helper_chain.cost_rub, suffix.cost_rub]
        cost = None if any(c is None for c in costs) else sum(costs)
        status = suffix.status if suffix.status != "ok" else "ok"
        chain = ChainResult(steps, status, suffix.arrive_on if status == "ok" else None, cost if status == "ok" else None, suffix.reason, suffix.kind, prefix.affected + main_chain.affected + helper_chain.affected + suffix.affected)
        lots = list(base.lots)
        lots[lot_idx] = LotPlan(lp.lot, chain, ready, lp.specs)
        draft = main.draft_cm(load)
        out.append(
            Variant(
                f"split-{helper.id}",
                "split",
                "Недогруз и перевалка",
                f"«{main.name}» идёт с {fmt_t(load)} (осадка {round(draft)} см), {fmt_t(rest)} — на «{helper.name}»",
                lots,
                actions=[
                    f"Перегрузить {fmt_t(rest)} на «{helper.name}» в узле {leg.from_node}",
                    f"Пройти «{leg.name}» с осадкой {round(draft)} см",
                ],
                resources=[helper.name, f"перевалка {fmt_t(rest)}"],
                why=f"С осадкой {round(draft)} см судно проходит участок даже по нижней границе прогноза; остаток идёт мелкосидящим судном.",
                limits=["Перевалка на рейде зависит от погоды: допущение не учитывает штормовые дни"],
            )
        )
    return out, rejected


def vessel_variants(inp: CalcInput, sim: Sim, base: Variant, lot_idx: int) -> tuple[list[Variant], list[dict]]:
    """Замена судна на лимитирующем участке, при необходимости несколькими рейсами."""
    lp = base.lots[lot_idx]
    k = first_problem_index(lp)
    rejected: list[dict] = []
    if k is None or k < 0 or k >= len(lp.specs):
        return [], rejected
    spec = lp.specs[k]
    leg = inp.legs[spec.leg_id]
    candidates = [
        v
        for v in sorted(inp.vessels.values(), key=lambda v: v.id)
        if v.id != spec.vessel_id and leg.id in v.legs and v.base_node == leg.from_node
    ]
    compatible = [v for v in candidates if inp.shipment.cargo_kind in v.cargo_kinds]
    if not compatible:
        names = ", ".join(v.name for v in candidates) or "других судов нет"
        rejected.append(
            {"template": "vessel", "title": "Другое судно", "reason": f"На участке «{leg.name}» нет судов для этого груза ({names})"}
        )
        return [], rejected
    ready, prev, holding, _, current = lot_start(inp, sim, lp.lot)
    out: list[Variant] = []
    for vessel in compatible:
        prefix = sim.run([replace(s) for s in lp.specs[:k]], ready, prev, holding)
        if prefix.status != "ok":
            rejected.append({"template": "vessel", "title": f"Другое судно: {vessel.name}", "reason": prefix.reason})
            continue
        at_node = prefix.arrive_on or ready
        trips = max(1, math.ceil((lp.lot.tonnes - 0.5) / vessel.capacity_t))
        busy: dict[str, list[tuple[date, date]]] = {}
        prev_v = lp.specs[k - 1].vessel_id if k > 0 else prev
        trip = sim.run([StepSpec(leg.id, vessel.id, lp.lot.tonnes, at_node)], at_node, prev_v, busy=busy)
        if trip.status != "ok":
            rejected.append({"template": "vessel", "title": f"Другое судно: {vessel.name}", "reason": trip.reason})
            continue
        trip_steps, trip_cost, arrive, affected = trip.steps, trip.cost_rub, trip.arrive_on, trip.affected
        suffix = sim.run([replace(s) for s in lp.specs[k + 1 :]], arrive, vessel.id, busy=busy)
        steps = ([current] if current else []) + prefix.steps + trip_steps + suffix.steps
        costs = [prefix.cost_rub, trip_cost, suffix.cost_rub]
        cost = None if any(c is None for c in costs) else sum(costs)
        chain = ChainResult(steps, suffix.status, suffix.arrive_on, cost if suffix.status == "ok" else None, suffix.reason, suffix.kind, prefix.affected + affected + suffix.affected)
        lots = list(base.lots)
        lots[lot_idx] = LotPlan(lp.lot, chain, ready, lp.specs)
        out.append(
            Variant(
                f"vessel-{vessel.id}",
                "vessel",
                "Другое судно",
                f"«{leg.name}» проходит «{vessel.name}»" + (f" за {trips} рейса" if trips > 1 else ""),
                lots,
                actions=[f"Заменить судно на участке «{leg.name}» на «{vessel.name}»"],
                resources=[vessel.name],
                why="Судно с меньшей осадкой проходит лимитирующий участок.",
            )
        )
    return out, rejected


# ---------- сравнение и выдача ----------


def rank_key(v: Variant, inp: CalcInput, delivered: float) -> tuple:
    status_rank = {"ok": 0, "blocked": 1, "unknown": 2}[v.status]
    by_due = v.tonnes_by(inp, inp.shipment.due_on, delivered)
    total = v.tonnes_by(inp, date.max, delivered)
    completion = v.completion() or date.max
    cost = v.cost()
    # При равной доставке приоритет получает вариант с меньшим ожиданием прохода
    # у поста с активным сигналом. За пределами горизонта варианты равнозначны.
    wait_days = 0
    for lot in v.lots:
        for step in lot.chain.steps:
            signal = inp.low_water_signals.get(step.leg_id)
            if signal and step.depart_on and signal["level"] != "normal":
                horizon = max(h["horizon_days"] for h in signal["horizons"] if h["alarm"])
                wait_days = max(wait_days, min(horizon, max(0, (step.depart_on - date.fromisoformat(signal["as_of"])).days)))
    return (
        status_rank,
        -round(by_due),
        round(inp.shipment.volume_t - total),
        wait_days,
        completion,
        0 if cost is not None else 1,
        cost if cost is not None else 0,
        len(v.affected()),
        v.id,
    )


WINDOW_CAUSE = {"water": "маловодье", "ice": "ледостав", "water_and_ice": "маловодье и ледостав"}


def prepare_plan(inp: CalcInput, sim: Sim, pos: Position) -> tuple[Variant, dict]:
    original = build_base(inp, sim, pos)
    initial = plan_status(inp, pos, original)
    fin = finance_assessment(inp, pos, original)
    initial["finance"] = fin
    if not fin or fin["status"] == "ok":
        return original, initial
    sim.finance_blocked = fin["status"] == "blocked"
    sim.cargo_ready_on = max(inp.as_of, fin["ready_on"] or inp.as_of)
    base = build_base(inp, sim, pos)
    finance_impact(inp, fin, original, base)
    if sim.finance_blocked or (fin["impact"] and initial["status"] == "on_track"):
        initial.update(status="risk", reason=fin["reason"], problem_leg=fin["leg_id"],
                       planned_passage_on=fin["shifted_depart_on"], window_closes_on=None, cause="finance")
        return base, initial
    return base, plan_status(inp, pos, base) | {"finance": fin}


def finance_assessment(inp: CalcInput, pos: Position, base: Variant) -> dict | None:
    """Правило применяется к поставкам до первой известной отгрузки."""
    if inp.finance is None or pos.delivered_t >= inp.shipment.volume_t - 0.5:
        return None
    if any(e.kind == "departed" and e.known_at <= inp.decision_at for e in inp.shipment.events):
        return None
    first = [lp.chain.steps[0] for lp in base.lots if lp.chain.steps]
    planned = min((st.depart_on for st in first if st.depart_on), default=None) or next(
        (p.depart_on for p in inp.shipment.plan if p.depart_on), None)
    res = finance_rule.assess(inp.finance, inp.as_of, planned)
    res |= {"impact": [], "reason": "", "leg_id": None, "shifted_depart_on": None, "ready_by": None}
    return res


def finance_impact(inp: CalcInput, res: dict, original: Variant, adjusted: Variant) -> None:
    planned = res["planned_depart_on"]
    issues = "; ".join(
        i["label"] + (f", ожидается {fmt_day(i['expected_on'])}" if i["expected_on"] else ", срок неизвестен")
        for i in res["issues"])
    if res["status"] == "blocked":
        res["impact"].append("Дата готовности груза к отгрузке неизвестна")
        res["reason"] = f"Финансы: {issues}. Отгрузка не может быть запланирована"
        return
    shift = res["shift_days"]
    if shift <= 0:
        res["reason"] = f"Финансы: {issues}. На плановую отгрузку не влияет"
        return
    res["shifted_depart_on"] = (planned + timedelta(days=shift)) if planned else None
    completion = original.completion()
    if completion and planned:
        # Самая поздняя готовность груза, при которой цепочка ещё успевает к сроку.
        res["ready_by"] = planned + timedelta(days=(inp.shipment.due_on - completion).days)
    arrival = adjusted.completion()
    if arrival and arrival > inp.shipment.due_on:
        res["impact"].append(
            f"груз придёт около {fmt_day(arrival)}, позже срока {fmt_day(inp.shipment.due_on)}")
    if original.status == "ok" and adjusted.status != "ok" and adjusted.problem():
        problem = adjusted.problem()
        res["impact"].append(problem.reason)
        res["leg_id"] = problem.leg_id
    for before, after in zip(original.lots, adjusted.lots):
        for st, actual in zip(before.chain.steps, after.chain.steps):
            leg = inp.legs[st.leg_id]
            if leg.mode != "river" or st.depart_on is None:
                continue
            moved = actual.depart_on
            if moved is None:
                continue
            if leg.open_to and moved > leg.open_to:
                res["impact"].append(f"выход на «{leg.name}» {fmt_day(moved)} — после закрытия навигации {fmt_day(leg.open_to)}")
                res["leg_id"] = res["leg_id"] or leg.id
            sig = inp.low_water_signals.get(leg.id)
            if sig and sig["level"] != "normal":
                h = min(x["horizon_days"] for x in sig["horizons"] if x["alarm"])
                closes_by = date.fromisoformat(sig["as_of"]) + timedelta(days=h)
                if st.depart_on <= closes_by < moved:
                    cause = WINDOW_CAUSE.get(sig.get("cause") or "water", "маловодье")
                    res["impact"].append(
                        f"проход «{leg.name}» сдвигается на {fmt_day(moved)} — за пределы {h} сут, в которые по ML "
                        f"вероятно закрытие окна ({cause}, пост {sig['name']})")
                    res["leg_id"] = res["leg_id"] or leg.id
    res["impact"] = list(dict.fromkeys(res["impact"]))
    tail = ("; ".join(res["impact"])) if res["impact"] else "на срок поставки не влияет"
    res["reason"] = f"Финансы: {issues}. Отгрузка сдвигается на {shift} сут: {tail}"
    if res["impact"] and res["ready_by"]:
        res["reason"] += f". Чтобы успеть к сроку, груз должен быть готов к отгрузке не позже {fmt_day(res['ready_by'])}"
    return


def plan_status(inp: CalcInput, pos: Position, base: Variant) -> dict:
    """Статус поставки по исходному плану на дату решения (без финансов)."""
    s = inp.shipment
    out: dict = {"problem_leg": None, "window_closes_on": None, "planned_passage_on": None}
    if pos.delivered_t >= s.volume_t - 0.5:
        out.update(status="delivered", reason="")
        return out
    if pos.stale:
        out.update(
            status="no_data",
            reason=f"Перевозчик не передавал отметки с {fmt_day(pos.last_known_on)}. Риск не оценивается: это пробел в данных, а не высокий риск.",
        )
        return out
    prob = base.problem()
    if base.status == "unknown":
        out.update(status="no_data", reason=prob.reason if prob else "Недостаточно данных")
        return out
    if base.status == "blocked" and prob:
        out["problem_leg"] = prob.leg_id
        out["planned_passage_on"] = prob.depart_on
        happening = prob.kind == "vessel" or (prob.depart_on is not None and prob.depart_on <= inp.as_of)
        out["window_closes_on"] = window_close(inp, base, prob) if prob.kind == "depth" else None
        out.update(status="delayed" if happening else "risk", reason=prob.reason)
        return out
    completion = base.completion()
    margin, lower = base.min_margin()
    if completion and completion > s.due_on:
        out.update(status="delayed", reason=f"По расчёту груз придёт {fmt_day(completion)}, позже срока {fmt_day(s.due_on)}")
        return out
    if lower is not None and lower < 0:
        step = min(
            (st for lp in base.lots for st in lp.chain.steps if st.lower_margin_cm is not None),
            key=lambda st: st.lower_margin_cm,
        )
        out["problem_leg"] = step.leg_id
        out["planned_passage_on"] = step.depart_on
        out.update(
            status="risk",
            reason=f"Запас глубины на «{inp.legs[step.leg_id].name}» около {round(step.margin_cm)} см — меньше неопределённости прогноза",
        )
        return out
    out.update(status="on_track", reason="")
    return out


def window_close(inp: CalcInput, base: Variant, prob: StepResult) -> date | None:
    """Последний день, когда то же судно с той же загрузкой ещё проходит участок."""
    leg = inp.legs[prob.leg_id]
    vessel = inp.vessels.get(prob.vessel_id or "")
    if vessel is None:
        return None
    sim = Sim(inp, Position([], 0, None, [], False, set(), None))
    dur = sim.duration(leg, vessel) or 1
    last = None
    day = inp.as_of
    while day <= (prob.depart_on or inp.as_of):
        r = StepResult(leg.id, vessel.id, prob.tonnes)
        sim.check_depth(leg, vessel, prob.tonnes, day, day + timedelta(days=dur), r)
        if r.status == "ok":
            last = day
        day += timedelta(days=1)
    return last


def build_base(inp: CalcInput, sim: Sim, pos: Position) -> Variant:
    lots = [plan_lot(inp, sim, lot) for lot in pos.lots]
    return Variant(
        "base",
        "base",
        "Исходный план",
        "Без изменений: суда, даты и загрузка по утверждённому плану",
        lots,
        why="План утверждён до навигации.",
    )


def calculate(inp: CalcInput) -> dict:
    sim_pos = reconstruct(inp)
    sim = Sim(inp, sim_pos)
    base, status = prepare_plan(inp, sim, sim_pos)
    delivered = sim_pos.delivered_t
    variants: list[Variant] = [base]
    rejected: list[dict] = []
    needs = status["status"] in ("risk", "delayed")
    result_status = "not_needed"
    reason = ""
    if status["status"] == "delivered":
        result_status, reason = "not_needed", "Груз доставлен"
    elif status["status"] == "no_data":
        result_status, reason = "insufficient_data", status["reason"]
    elif needs and status.get("cause") == "finance":
        # Исходный план по логистике в порядке: перестановка судов и дат не поможет, пока груз не готов.
        result_status = "no_feasible_alternative"
        reason = "Причина риска — финансы: варианты перевозки не помогут, пока груз не готов к отгрузке. Нужно ускорить оплату или подписание контракта."
    elif needs:
        lot_idx = next(
            (i for i, lp in enumerate(base.lots) if lp.chain.status != "ok"),
            next((i for i, lp in enumerate(base.lots) if lp.chain.arrive_on and lp.chain.arrive_on > inp.shipment.due_on), 0),
        )
        for generator in (shift_variants, split_variants, vessel_variants):
            if generator is shift_variants:
                found, rej = generator(inp, sim, base, lot_idx, delivered)
            else:
                found, rej = generator(inp, sim, base, lot_idx)
            variants += found
            rejected += rej
        base_key = rank_key(base, inp, delivered)
        improving = [v for v in variants[1:] if v.status == "ok" and rank_key(v, inp, delivered) < base_key]
        rejected += [
            {"template": v.template, "title": v.title, "reason": (v.problem().reason if v.problem() else "Не лучше исходного плана")}
            for v in variants[1:]
            if v not in improving
        ]
        variants = [base] + sorted(improving, key=lambda v: rank_key(v, inp, delivered))
        if improving:
            result_status = "alternatives"
        else:
            result_status = "no_feasible_alternative"
            reason = "Проверены все варианты из перебора: ни один не лучше исходного плана."

    out_variants = [variant_payload(inp, v, delivered) for v in variants]
    alts = [v for v in out_variants if not v["is_base"]]
    if alts:
        alts[0]["tags"].append("Рекомендуется")
        earliest = min(alts, key=lambda v: v["completion_on"] or "9999")
        earliest["tags"].append("Самая ранняя")
        known = [v for v in alts if v["cost_rub"] is not None]
        if known:
            cheapest = min(known, key=lambda v: v["cost_rub"])
            cheapest["tags"].append("Дешевле других")
    tradeoff = None
    if len(alts) > 1:
        earliest = min(alts, key=lambda v: v["completion_on"] or "9999")
        known = [v for v in alts if v["cost_rub"] is not None]
        if known:
            cheapest = min(known, key=lambda v: v["cost_rub"])
            if earliest["cost_rub"] is not None and earliest["cost_rub"] > cheapest["cost_rub"]:
                diff = earliest["cost_rub"] - cheapest["cost_rub"]
                tradeoff = (
                    f"«{earliest['title']}» быстрее, но дороже на {diff / 1e6:.1f} млн ₽, чем «{cheapest['title']}»"
                )

    return {
        "algorithm_version": ALGORITHM_VERSION,
        "ranking_rule": RANKING_RULE,
        "result_status": result_status,
        "reason": reason,
        "shipment_status": status,
        "position": position_payload(inp, sim_pos),
        "variants": out_variants,
        "rejected": rejected,
        "tradeoff": tradeoff,
    }


def position_payload(inp: CalcInput, pos: Position) -> dict:
    return {
        "delivered_t": round(pos.delivered_t, 1),
        "last_known_on": pos.last_known_on.isoformat() if pos.last_known_on else None,
        "stale": pos.stale,
        "lots": [
            {
                "tonnes": round(lot.tonnes, 1),
                "state": "in_transit" if lot.transit_leg else "waiting",
                "node_id": lot.node,
                "leg_id": lot.transit_leg,
                "departed_on": lot.departed_on.isoformat() if lot.departed_on else None,
            }
            for lot in pos.lots
        ],
        "unavailable_vessels": [
            {"vessel_id": u.vessel_id, "until": u.ends_on.isoformat() if u.ends_on else None, "note": u.note}
            for u in pos.unavailable
        ],
    }


def step_payload(inp: CalcInput, s: StepResult) -> dict:
    vessel = inp.vessels.get(s.vessel_id or "")
    return {
        "leg_id": s.leg_id,
        "leg_name": inp.legs[s.leg_id].name,
        "vessel_id": s.vessel_id,
        "vessel_name": vessel.name if vessel else None,
        "tonnes": round(s.tonnes, 1),
        "depart_on": s.depart_on.isoformat() if s.depart_on else None,
        "arrive_on": s.arrive_on.isoformat() if s.arrive_on else None,
        "transship_days": s.transship_days,
        "wait_days": s.wait_days,
        "draft_cm": s.draft_cm,
        "depth_margin_cm": s.margin_cm,
        "depth_margin_lower_cm": s.lower_margin_cm,
        "limiting_segment_id": s.limiting,
        "status": s.status,
        "reason": s.reason,
        "cost_rub": round(s.cost_rub) if s.cost_rub is not None else None,
        "note": s.note,
    }


def variant_payload(inp: CalcInput, v: Variant, delivered: float) -> dict:
    s = inp.shipment
    by_due = v.tonnes_by(inp, s.due_on, delivered)
    total = v.tonnes_by(inp, date.max, delivered)
    completion = v.completion()
    cost = v.cost()
    margin, lower = v.min_margin()
    legs: list[str] = []
    for lp in v.lots:
        for st in lp.chain.steps:
            if st.leg_id not in legs:
                legs.append(st.leg_id)
    for lp in v.lots:
        for spec in lp.specs:
            if spec.leg_id not in legs:
                legs.append(spec.leg_id)
    water = delivered
    for lp in v.lots:
        if lp.chain.status == "ok" and not any(inp.legs[st.leg_id].mode == "winter_road" for st in lp.chain.steps):
            water += lp.lot.tonnes
    limits = list(v.limits)
    for station in {sig["point_id"]: sig for lid, sig in inp.low_water_signals.items() if lid in legs}.values():
        if station["level"] != "normal":
            cause = WINDOW_CAUSE.get(station.get("cause") or "water", "маловодье")
            limits.append(f"ML: риск {'маловодья' if cause == 'маловодье' else 'закрытия окна (' + cause + ')'} у поста {station['name']}. При равном объёме доставки предпочтителен ранний проход.")
    prob = v.problem()
    if prob:
        limits.insert(0, prob.reason)
    if lower is not None and lower < 0 and margin is not None and margin >= 0:
        limits.append(f"Запас глубины около {round(margin)} см меньше неопределённости прогноза")
    if cost is None:
        limits.append("Стоимость неизвестна: для части ресурсов нет тарифа")
    affected = []
    for a in v.affected():
        meta = inp.shipments_meta.get(a.shipment_id)
        affected.append(
            {
                "shipment_id": a.shipment_id,
                "cargo": meta[0] if meta else None,
                "category": meta[1] if meta else None,
                "vessel_id": a.vessel_id,
                "shift_days": a.shift_days,
            }
        )
    return {
        "id": v.id,
        "template": v.template,
        "is_base": v.id == "base",
        "title": v.title,
        "summary": v.summary,
        "status": v.status,
        "actions": v.actions,
        "resources": v.resources,
        "why": v.why,
        "limits": limits,
        "legs": legs,
        "lots": [
            {"tonnes": round(lp.lot.tonnes, 1), "status": lp.chain.status, "arrive_on": lp.chain.arrive_on.isoformat() if lp.chain.arrive_on else None, "steps": [step_payload(inp, st) for st in lp.chain.steps]}
            for lp in v.lots
        ],
        "delivered_by_due_t": round(by_due, 1),
        "delivered_total_t": round(total, 1),
        "delivered_in_navigation_t": round(water, 1),
        "undelivered_t": round(s.volume_t - total, 1),
        "completion_on": completion.isoformat() if completion else None,
        "delay_days": (completion - s.due_on).days if completion else None,
        "cost_rub": round(cost) if cost is not None else None,
        "cost_known": cost is not None,
        "min_depth_margin_cm": margin,
        "min_depth_margin_lower_cm": lower,
        "affected": affected,
        "tags": [],
    }


def evaluate_status(inp: CalcInput) -> dict:
    """Быстрая оценка статуса для списка поставок: только исходный план."""
    pos = reconstruct(inp)
    sim = Sim(inp, pos)
    base, status = prepare_plan(inp, sim, pos)
    completion = base.completion()
    return {
        "status": status,
        "position": position_payload(inp, pos),
        "base": variant_payload(inp, base, pos.delivered_t),
        "completion_on": completion,
        "done_steps": sorted(pos.done_steps),
        "current_step": pos.current_step,
        "lots": pos.lots,
    }
