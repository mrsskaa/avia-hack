"""Риск-радар завоза: инференс ML-модели маловодья без sklearn и numpy.

Модель — логистическая регрессия, экспортированная из research/rivers-dataset/scripts/ml_pipeline.py
в data/risk_model.json (среднее и масштаб признаков, коэффициенты, порог тревоги). Признаки
посчитаны конвейером данных и лежат в data/features_2016_2026.csv (реальные GloFAS + ERA5).

Событие: «в ближайшие h суток расход у поста хотя бы раз опустится ниже порога проходимости Q_nav».
Уровни: «тревога» — p(14 сут) ≥ порога h=14; «внимание» — p(30 сут) ≥ порога h=30; иначе «норма».
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("data")
HORIZONS = (14, 30)
MODEL_VERSIONS = ("production", "until_2025")
POINT_NAMES = {
    "dzhangky": ("Яна", "Джангкы (Усть-Куйга)"),
    "ubileinaya": ("Яна", "Юбилейная"),
    "vorontsovo": ("Индигирка", "Воронцово"),
    "kolymskoye": ("Колыма", "Колымское"),
    "tabaga": ("Лена", "Табага (Якутск)"),
    "tura": ("Нижняя Тунгуска", "Тура"),
}


class RiskDataError(LookupError):
    """Нет данных для поста или даты."""


@dataclass(frozen=True)
class Prediction:
    horizon_days: int
    probability: float
    threshold: float
    alarm: bool
    factors: list[dict]


@lru_cache(maxsize=1)
def model() -> dict:
    return json.loads((DATA / "risk_model.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def metrics() -> dict:
    return json.loads((DATA / "metrics_report.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def features() -> dict[tuple[str, date], dict[str, float]]:
    rows: dict[tuple[str, date], dict[str, float]] = {}
    with (DATA / "features_2016_2026.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r.pop("point"), date.fromisoformat(r.pop("date")))
            r.pop("river")
            rows[key] = {k: float(v) for k, v in r.items() if v != ""}
    return rows


def points() -> list[dict]:
    q_nav = model()["q_nav_m3s"]
    return [{"point_id": p, "river": rv, "name": nm, "q_nav_m3s": q_nav[p]} for p, (rv, nm) in POINT_NAMES.items()]


def row(point: str, on: date) -> dict[str, float]:
    if point not in POINT_NAMES:
        raise RiskDataError(f"Неизвестный пост {point}")
    r = features().get((point, on))
    if r is None:
        raise RiskDataError(f"Для поста {point} нет признаков на {on.isoformat()} (доступно апрель–октябрь 2016–2026)")
    return r


def predict(point: str, on: date, horizon: int, version: str = "production") -> Prediction:
    m = model()["models"][version][str(horizon)]
    r = dict(row(point, on))
    r["rec_margin"] = r["margin"] - r["recession_k_per_day"] * horizon
    labels = model()["feature_labels_ru"]
    z = [(r[f] - mu) / sd for f, mu, sd in zip(m["features"], m["mean"], m["scale"])]
    contrib = [c * x for c, x in zip(m["coef"], z)]
    logit = m["intercept"] + sum(contrib)
    p = 1 / (1 + math.exp(-logit))
    top = sorted(zip(m["features"], contrib), key=lambda t: abs(t[1]), reverse=True)[:5]
    factors = [{"feature": f, "label": labels.get(f, f), "contribution": round(c, 3),
                "direction": "повышает риск" if c > 0 else "снижает риск"} for f, c in top]
    return Prediction(horizon, round(p, 4), m["alarm_threshold"], p >= m["alarm_threshold"], factors)


def level(p14: Prediction, p30: Prediction) -> str:
    if p14.alarm:
        return "alarm"
    if p30.alarm:
        return "watch"
    return "normal"


def forecast(point: str, on: date, version: str = "production") -> dict:
    r = row(point, on)
    preds = {h: predict(point, on, h, version) for h in HORIZONS}
    rv, nm = POINT_NAMES[point]
    return {
        "point_id": point, "river": rv, "name": nm, "as_of": on.isoformat(),
        "model_version": f"{model()['version']}/{version}",
        "event": "Расход хотя бы раз опустится ниже порога проходимости Q_nav в течение горизонта",
        "q_m3s": round(r["q_m3s"], 1), "q_nav_m3s": r["q_nav_m3s"],
        "q_norm_m3s": round(math.exp(r["lq_clim"]) * r["catchment_area_km2"] * 1e6 / 1000 / 86400, 1),
        "level": level(preds[14], preds[30]),
        "horizons": [p.__dict__ for p in preds.values()],
    }


def timeline(point: str, start: date, end: date, version: str = "production") -> list[dict]:
    out, day = [], start
    while day <= end:
        try:
            f = forecast(point, day, version)
            out.append({"date": f["as_of"], "q_m3s": f["q_m3s"], "q_nav_m3s": f["q_nav_m3s"], "q_norm_m3s": f["q_norm_m3s"],
                        "p14": f["horizons"][0]["probability"], "p30": f["horizons"][1]["probability"], "level": f["level"]})
        except RiskDataError:
            pass
        day += timedelta(days=1)
    if not out:
        raise RiskDataError(f"Нет данных для {point} за {start}—{end}")
    return out


def scenario_tura_2026() -> dict:
    result = json.loads((DATA / "tura_2026_replay_result.json").read_text(encoding="utf-8"))
    result["logistics"] = json.loads((DATA / "tura_2026_logistics.json").read_text(encoding="utf-8"))
    return result
