"""Read-only shipment tools. Evidence text is rendered here, never by the LLM."""

import re
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from functools import cached_property

from ..operations import service
from ..operations.context import CorridorContext
from ..operations.engine import (
    Sim, Variant, calculate, prepare_plan, plan_lot, reconstruct, variant_payload,
    vessel_variants,
)
from ..operations.forecast import SYNTHETIC_SOURCE
from .schemas import Change, Fact

SHIPMENT_STATUS = {
    "risk": "есть риск задержки", "delayed": "поставка задерживается", "delivered": "груз доставлен",
    "no_data": "данных недостаточно", "on_track": "поставка идёт по плану",
}
SIGNAL_LEVEL = {"alarm": "тревога", "watch": "внимание", "normal": "норма"}
WINDOW_CAUSE = {"water": "маловодье", "ice": "ледостав", "water_and_ice": "маловодье и ледостав"}


def display(value, unit: str = "") -> str:
    if isinstance(value, date):
        return value.strftime("%d.%m") + unit
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return display(date.fromisoformat(value), unit)
    if isinstance(value, (int, float, Decimal)):
        number = Decimal(str(value))
        if unit == " ₽" and abs(number) >= 1_000_000:
            millions = (number / 1_000_000).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            return f"{str(millions).replace('.', ',')} млн ₽"
        whole, dot, fraction = format(number.normalize(), ",f").partition(".")
        value = whole.replace(",", " ") + ("," + fraction if dot else "")
    return f"{value}{unit}"


def fact(label: str, value, source: str, unit: str = "") -> Fact:
    return Fact(label=label, value=display(value, unit), source=source)


def statement(text: str) -> str:
    return re.sub(r"[.!?]\s+(?=[А-ЯЁ])", ", ", text.rstrip(".!? ")) + "."


def depth_facts(reason: str, source: str) -> list[Fact]:
    match = re.search(
        r"(\d{2}\.\d{2}) прогнозная глубина (\d+) см, а нужно не меньше (\d+) см "
        r"\(осадка (\d+) \+ запас (\d+)\)", reason,
    )
    if not match:
        return []
    labels = ("Дата ограничения", "Глубина при ограничении", "Минимум для прохода", "Осадка", "Запас под килем")
    return [fact(label, value, source, "" if index == 0 else " см")
            for index, (label, value) in enumerate(zip(labels, match.groups()))]


@dataclass(frozen=True)
class Evidence:
    id: str
    text: str
    facts: list[Fact] = field(default_factory=list)


def option_evidence(option: dict, source: str, prefix: str = "", key: str | None = None) -> Evidence:
    title = option["title"]
    facts = [fact("Объём к сроку", option["delivered_by_due_t"], source, " т")]
    details = [f"к сроку {facts[0].value}"]
    if option["completion_on"]:
        facts.append(fact("Дата доставки", option["completion_on"], source))
        details.append(f"доставка {facts[-1].value}")
    if option["cost_rub"] is None:
        details.append("стоимость не оценена")
    else:
        facts.append(fact("Стоимость", option["cost_rub"], source, " ₽"))
        details.append(f"стоимость {facts[-1].value}")
    if option["status"] != "ok" and option.get("limits"):
        reason = option["limits"][0]
        leg = next(
            (step["leg_name"] for lot in option.get("lots", []) for step in lot["steps"]
             if step["reason"] == reason),
            None,
        )
        details.append(f"участок «{leg}» — {reason}" if leg else reason)
        facts.extend(depth_facts(reason, source))
    return Evidence(key or option["id"], statement(f"{prefix}«{title}»: " + ", ".join(details)), facts)


@dataclass
class ShipmentTools:
    ctx: CorridorContext
    shipment_id: str
    as_of: date
    saved: dict | None = None
    selected_variant: str | None = None

    @cached_property
    def inp(self):
        return self.ctx.calc_input(self.shipment_id, self.as_of)

    @cached_property
    def calculation(self) -> dict:
        return self.saved if self.saved is not None else calculate(self.inp)

    @cached_property
    def shipment(self) -> dict:
        return service.summary(self.ctx, self.shipment_id, self.as_of, detail=True)

    def get_shipment(self) -> list[Evidence]:
        data = self.shipment
        source = "get_shipment"
        status = SHIPMENT_STATUS.get(data["status"])
        reason = data["status_reason"]
        if data["problem_leg_id"] and data["status"] in {"risk", "delayed"}:
            leg = self.ctx.legs[data["problem_leg_id"]].name
            status = f"{status} на участке «{leg}»"
        risk = f"{status}: {reason}" if status and reason else status or reason or "Статус поставки не уточнён"
        facts = [fact("Объём", data["volume_t"], source, " т"), fact("Срок поставки", data["due_on"], source)]
        route = " → ".join(stage["label"] for stage in data["stages"] if stage["leg_id"])
        result = [
            Evidence("status", statement(risk), depth_facts(reason, source)),
            Evidence("shipment", statement(
                f"Поставка {data['id']}: {data['cargo']}, {facts[0].value}, "
                f"назначение — {data['destination_name']}, срок {facts[1].value}"), facts),
            Evidence("route", statement(f"Маршрут: {route or 'нет данных'}, судно: {data['transport']}")),
        ]
        finance = data.get("finance")
        if finance and finance["status"] != "ok":
            result.append(Evidence("finance", statement(f"{finance['reason']} ({finance['source']})")))
        return result

    def get_calculation(self) -> list[Evidence]:
        data = self.calculation
        source = "get_calculation"
        result = []
        if data["result_status"] != "alternatives":
            labels = {
                "insufficient_data": "В расчёте недостаточно данных",
                "no_feasible_alternative": "Выполнимых альтернатив не найдено",
                "not_needed": "Корректировка не требуется",
            }
            text = labels[data["result_status"]]
            if data["reason"]:
                text += f": {data['reason']}"
            result.append(Evidence("calculation_status", statement(text)))
        for index, option in enumerate(data["variants"]):
            prefix = "" if option["is_base"] else f"Вариант {index} — "
            if option["id"] == self.selected_variant:
                prefix = "Выбранный " + prefix.lower() if prefix else "Выбран "
            result.append(option_evidence(option, source, prefix, key=f"option_{index}"))
            if option["why"] and not option["is_base"]:
                result.append(Evidence(f"why_{index}", statement(f"«{option['title']}»: {option['why']}")))
        if data["result_status"] == "alternatives":
            result.append(Evidence("ranking", (
                "Сравнение учитывает выполнимость прохода, объём к сроку, недовоз, "
                "сроки и стоимость, а при активном сигнале маловодья учитывает ранний проход."
            )))
            if data["tradeoff"]:
                result.append(Evidence("tradeoff", statement(data["tradeoff"])))
        return result

    def get_forecast(self, *, include_normal: bool = False) -> list[Evidence]:
        data = service.shipment_forecast(self.ctx, self.shipment_id, self.as_of)
        source = "get_forecast"
        result = []
        passage = data["planned_passage_on"]
        day = passage.isoformat() if isinstance(passage, date) else passage
        sections = [(s, data["leg_name"], day, data["threshold_cm"]) for s in data["segments"]]
        seen = {s["segment_id"] for s in data["segments"]}
        for lot in self.shipment["base_plan"]["lots"]:
            for step in lot["steps"]:
                leg = self.inp.legs[step["leg_id"]]
                if step["note"] == "в пути" or not leg.depth_checked:
                    continue
                for segment_id in leg.segment_ids:
                    if segment_id not in seen and segment_id in self.inp.forecasts:
                        section = service.forecast_payload(self.inp.forecasts[segment_id])
                        sections.append((section, leg.name, step["depart_on"], None))
                        seen.add(segment_id)
        for index, (segment, leg_name, start_day, threshold) in enumerate(sections):
            point = next((p for p in segment["points"] if p["date"].isoformat() == start_day), None)
            if segment["availability"] != "ok" or point is None or point["value"] is None:
                text = segment["reason"] or "На дату начала прохода прогноза глубины нет"
                result.append(Evidence(f"depth_{index}", statement(f"{leg_name}: {text}")))
                continue
            facts = [fact("Начало прохода", start_day, source), fact("Глубина на начало прохода", point["value"], source, " см")]
            text = f"На начало прохода участка «{leg_name}» ({facts[0].value}) прогноз глубины — {facts[1].value}"
            if threshold is not None:
                facts.append(fact("Минимум для прохода", threshold, source, " см"))
                text += f" при требуемом минимуме {facts[-1].value}"
            result.append(Evidence(f"depth_{index}", statement(text), facts))
        if not result:
            result.append(Evidence("depth_missing", "В расчёте нет прогноза глубины для оставшегося маршрута."))
        for index, signal in enumerate(data["low_water_signals"]):
            if signal["level"] == "normal" and not include_normal:
                continue
            combined = signal.get("mode") == "water_and_ice"
            what = "Риск закрытия окна" if combined else "Риск маловодья"
            probabilities = [
                fact(f"{what} на {h['horizon_days']} суток",
                     f"{display(Decimal(str(h['probability'])) * 100)} %", source)
                for h in signal["horizons"]
            ]
            summary = ", ".join(f"{p.label.lower()} — {p.value}" for p in probabilities)
            model = "По моделям воды и льда (агрегатор)" if combined else "По модели расхода воды"
            cause = f", причина — {WINDOW_CAUSE[signal['cause']]}" if combined and signal.get("cause") else ""
            result.append(Evidence(f"signal_{index}", statement(
                f"{model} на гидропосту «{signal['name']}»: {summary} "
                f"(сигнал — {SIGNAL_LEVEL[signal['level']]}{cause})"), probabilities))
            horizon = next((h for h in signal["horizons"] if h["alarm"]), signal["horizons"][0])
            factors = ", ".join(f"«{f['label']}» {f['direction']}" for f in horizon["factors"][:3])
            if factors:
                result.append(Evidence(f"factors_{index}", statement(f"Основные факторы у этого поста: {factors}")))
        if not data["low_water_signals"]:
            result.append(Evidence("signal_missing", "В расчёте нет оценки ML риска маловодья для оставшегося маршрута."))
        return result

    def get_assumptions(self) -> list[Evidence]:
        inp = self.inp
        plan = inp.shipment.plan
        labels = []
        if any(self.ctx.vessels[p.vessel_id].assumption for p in plan if p.vessel_id in self.ctx.vessels):
            labels.append("параметры судов и их тарифы при наличии")
        route_legs = {p.leg_id for p in plan}
        if any(row["id"] in route_legs and (row["assumption"] or row["length_assumption"]) for row in self.ctx.leg_rows):
            labels.append("часть параметров маршрута")
        if any(row["assumption"] for row in self.ctx.parameter_rows):
            labels.append("часть параметров расчёта")
        if any(f.source == SYNTHETIC_SOURCE and f.availability == "ok" for f in inp.forecasts.values()):
            labels.append("прогноз доступной глубины")
        return [Evidence("assumptions", statement("Синтетические данные или допущения демо: " + ", ".join(labels)))] if labels else []

    def what_if(self, change: Change) -> list[Evidence]:
        inp = self.inp
        pos = reconstruct(inp)
        sim = Sim(inp, pos)
        base, status = prepare_plan(inp, sim, pos)
        if sim.finance_blocked:
            return self._unavailable(status["reason"])
        lot_index = next((i for i, lp in enumerate(base.lots) if lp.chain.status != "ok"), 0)
        if not base.lots or not base.lots[lot_index].specs:
            return self._unavailable("В расчёте нет предстоящего рейса для пересчёта.")
        if status["status"] == "no_data":
            return self._unavailable("В расчёте недостаточно данных о текущем исполнении поставки.")
        lp = base.lots[lot_index]
        source = "what_if"
        if change.kind == "vessel":
            options, rejected = vessel_variants(inp, sim, base, lot_index)
            option = next((v for v in options if v.id == f"vessel-{change.vessel_id}"), None)
            if option is None:
                vessel = inp.vessels.get(change.vessel_id or "")
                rejection = next((r["reason"] for r in rejected if vessel and vessel.name in r["title"]), "")
                return self._unavailable(rejection or "В расчёте нет выполнимой замены на указанное судно.")
            out = variant_payload(inp, option, pos.delivered_t)
            return [option_evidence(out, source, "Пробный расчёт: ", "what_if_result")]
        if lp.lot.transit_leg:
            return self._unavailable("Для партии в пути этот пересчёт недоступен.")
        lots = list(base.lots)
        first = lp.specs[0]
        if change.kind == "shift":
            if not change.days or first.not_before is None:
                return self._unavailable("В расчёте нет плановой даты выхода или не указан сдвиг.")
            requested = first.not_before + timedelta(days=change.days)
            if requested < inp.as_of:
                return self._unavailable("Запрошенная дата выхода уже прошла на дату расчёта.")
            specs = [replace(first, not_before=requested), *lp.specs[1:]]
            lots[lot_index] = plan_lot(inp, sim, lp.lot, override=specs)
            title = "Сдвиг отправки"
            facts = [fact("Запрошенная дата выхода", requested, source)]
            actual = lots[lot_index].chain.steps[0].depart_on if lots[lot_index].chain.steps else None
            timing = f"Запрошенный выход {facts[0].value}"
            if actual and actual != requested:
                facts.append(fact("Выход по расчёту", actual, source))
                timing += f", по расчёту выход {facts[-1].value}"
            note = Evidence("what_if_change", statement(timing), facts)
        else:
            if change.tonnes is None or change.tonnes >= lp.lot.tonnes:
                return self._unavailable("Укажи новый объём меньше объёма партии в исходном плане.")
            reduced = replace(lp.lot, tonnes=change.tonnes)
            specs = [replace(spec, tonnes=change.tonnes) for spec in lp.specs]
            lots[lot_index] = plan_lot(inp, sim, reduced, override=specs)
            title = "Отправка с уменьшенной загрузкой"
            facts = [fact("Новый объём партии", reduced.tonnes, source, " т")]
            note = Evidence("what_if_change", statement(
                f"Пробный расчёт для партии {facts[0].value}, доставка остального груза не рассчитана"), facts)
        variant = Variant("what-if", change.kind, title, "", lots)
        out = variant_payload(inp, variant, pos.delivered_t)
        return [note, option_evidence(out, source, "", "what_if_result")]

    @staticmethod
    def _unavailable(text: str) -> list[Evidence]:
        return [Evidence("what_if_unavailable", statement(text))]
