"""Граница с ML: ForecastProvider.

Запрос: corridor_id, segment_id, момент решения и горизонт. Ответ: показатель, единица, значения по
датам с границами, дата выпуска, источник, версия и состояние доступности. Сейчас подключён локальный
провайдер синтетических прогнозов. Модель ML-команды подключается реализацией того же протокола.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Protocol

from .domain import Forecast, ForecastPoint

SYNTHETIC_SOURCE = "northway-synthetic"
SYNTHETIC_VERSION = "synthetic-0.1"
ISSUE_HOUR = 6  # выпуск прогноза ежедневно в 06:00 местного времени


@dataclass(frozen=True)
class ForecastRequest:
    corridor_id: str
    segment_id: str
    decision_at: datetime
    horizon_days: int


class ForecastProvider(Protocol):
    def get(self, request: ForecastRequest) -> Forecast: ...


@dataclass(frozen=True)
class SeriesPiece:
    starts_on: date
    ends_on: date
    anchor: date
    value: float
    slope: float


@dataclass(frozen=True)
class SyntheticSeries:
    corridor_id: str
    segment_id: str
    metric: str
    unit: str
    pieces: tuple[SeriesPiece, ...]
    noise_cm: float
    band_base_cm: float
    band_per_day_cm: float
    missing_observations: frozenset[date]

    def truth(self, on: date) -> float | None:
        for p in self.pieces:
            if p.starts_on <= on <= p.ends_on:
                return p.value + p.slope * (on - p.anchor).days
        return None


class SyntheticForecastProvider:
    """Детерминированный прогноз: наблюдения до даты выпуска, прогноз с расширяющимся интервалом после.

    Наблюдения после момента решения не попадают в ответ: прогноз выпускается на последнюю дату
    выпуска не позже момента решения.
    """

    def __init__(self, series: list[SyntheticSeries], tz: timezone):
        self.series = {(s.corridor_id, s.segment_id): s for s in series}
        self.tz = tz

    def issued_at(self, decision_at: datetime) -> datetime:
        local = decision_at.astimezone(self.tz)
        issue = datetime.combine(local.date(), time(ISSUE_HOUR), self.tz)
        if local < issue:
            issue -= timedelta(days=1)
        return issue

    def get(self, request: ForecastRequest) -> Forecast:
        series = self.series.get((request.corridor_id, request.segment_id))
        if series is None:
            return Forecast(
                request.corridor_id,
                request.segment_id,
                "available_depth",
                "cm",
                None,
                SYNTHETIC_SOURCE,
                SYNTHETIC_VERSION,
                "no_data",
                reason=f"Для участка {request.segment_id} нет ни измерений, ни прогноза",
            )
        issued = self.issued_at(request.decision_at)
        issue_day = issued.date()
        points: list[ForecastPoint] = []
        start = issue_day - timedelta(days=21)
        end = issue_day + timedelta(days=request.horizon_days)
        day = start
        while day <= end:
            truth = series.truth(day)
            if truth is not None:
                index = (day - date(2026, 1, 1)).days
                if day <= issue_day:
                    if day not in series.missing_observations:
                        value = round(truth + series.noise_cm * math.sin(index * 1.3), 1)
                        points.append(ForecastPoint(day, value, None, None, True))
                else:
                    lead = (day - issue_day).days
                    band = series.band_base_cm + series.band_per_day_cm * lead
                    points.append(
                        ForecastPoint(day, round(truth, 1), round(truth - band, 1), round(truth + band, 1), False)
                    )
            day += timedelta(days=1)
        if series.metric != "available_depth":
            return Forecast(
                request.corridor_id,
                request.segment_id,
                series.metric,
                series.unit,
                issued,
                SYNTHETIC_SOURCE,
                SYNTHETIC_VERSION,
                "needs_mapping",
                tuple(points),
                reason=(
                    "Прогнозируется уровень на посту. Для расчёта осадки нужна обоснованная привязка "
                    "уровня поста к доступной глубине участка, её пока нет."
                ),
            )
        return Forecast(
            request.corridor_id,
            request.segment_id,
            series.metric,
            series.unit,
            issued,
            SYNTHETIC_SOURCE,
            SYNTHETIC_VERSION,
            "ok",
            tuple(points),
        )
