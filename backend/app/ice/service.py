"""Экспериментальная модель льда: вероятность ледостава в ближайшие 14 и 30 суток.

Отдельно от модели маловодья (app/risk): своя модель, свои признаки, свои пороги. Логистическая
регрессия экспортирована из research/rivers-dataset/scripts/ice_pipeline.py в data/ice_model.json,
инференс без sklearn и numpy. Признаки — data/ice_features.csv (ERA5 + GloFAS, август–ноябрь 2016–2026,
12 постов). Обучение — по датам ледостава MODIS на 9 постах; на Яне и Индигирке модель применяется
без собственных наблюдений (проверено переносом на посты, которых модель не видела).
"""

from __future__ import annotations

import csv
import json
import math
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("data")
HORIZONS = (14, 30)
POINT_NAMES = {
    "dzhangky": ("Яна", "Джангкы (Усть-Куйга)"), "ubileinaya": ("Яна", "Юбилейная"),
    "vorontsovo": ("Индигирка", "Воронцово"), "kolymskoye": ("Колыма", "Колымское"),
    "srednekolymsk": ("Колыма", "Среднеколымск"), "tabaga": ("Лена", "Табага (Якутск)"),
    "kusur": ("Лена", "Кюсюр"), "okhotsky_perevoz": ("Алдан", "Охотский Перевоз"),
    "verkhoyansky_perevoz": ("Алдан", "Верхоянский Перевоз"), "suntar": ("Вилюй", "Сунтар"),
    "khatyrik_khomo": ("Вилюй", "Хатырык-Хомо"), "tura": ("Нижняя Тунгуска", "Тура"),
}


class IceDataError(LookupError):
    """Нет данных для поста или даты."""


@lru_cache(maxsize=1)
def model() -> dict:
    return json.loads((DATA / "ice_model.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def features() -> dict[tuple[str, date], dict[str, float]]:
    rows: dict[tuple[str, date], dict[str, float]] = {}
    with (DATA / "ice_features.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r.pop("point"), date.fromisoformat(r.pop("date")))
            r.pop("river")
            rows[key] = {k: float(v) for k, v in r.items() if v != ""}
    return rows


def points() -> list[dict]:
    observed = set(model()["labels_points"])
    return [{"point_id": p, "river": rv, "name": nm, "has_ice_observations": p in observed}
            for p, (rv, nm) in POINT_NAMES.items()]


def predict(point: str, on: date, horizon: int) -> dict:
    if point not in POINT_NAMES:
        raise IceDataError(f"Неизвестный пост {point}")
    r = features().get((point, on))
    if r is None:
        raise IceDataError(f"Для поста {point} нет ледовых признаков на {on.isoformat()} (доступно август–ноябрь 2016–2026)")
    m = model()["models"][str(horizon)]
    labels = model()["feature_labels_ru"]
    contrib = [c * (r[f] - mu) / sd for f, mu, sd, c in zip(m["features"], m["mean"], m["scale"], m["coef"])]
    p = 1 / (1 + math.exp(-(m["intercept"] + sum(contrib))))
    top = sorted(zip(m["features"], contrib), key=lambda t: abs(t[1]), reverse=True)[:5]
    return {"horizon_days": horizon, "probability": round(p, 4), "threshold": m["alarm_threshold"],
            "alarm": p >= m["alarm_threshold"],
            "factors": [{"feature": f, "label": labels.get(f, f), "contribution": round(c, 3),
                         "direction": "приближает ледостав" if c > 0 else "отдаляет ледостав"} for f, c in top]}


def forecast(point: str, on: date) -> dict:
    preds = [predict(point, on, h) for h in HORIZONS]
    level = "alarm" if preds[0]["alarm"] else "watch" if preds[1]["alarm"] else "normal"
    rv, nm = POINT_NAMES[point]
    return {"point_id": point, "river": rv, "name": nm, "as_of": on.isoformat(),
            "model_version": model()["version"], "status": model()["status"],
            "event": "Ледостав в ближайшие 14 / 30 суток",
            "has_ice_observations": point in set(model()["labels_points"]),
            "level": level, "horizons": preds}


def timeline(point: str, start: date, end: date) -> list[dict]:
    out, day = [], start
    while day <= end:
        try:
            f = forecast(point, day)
            out.append({"date": f["as_of"], "p14": f["horizons"][0]["probability"],
                        "p30": f["horizons"][1]["probability"], "level": f["level"]})
        except IceDataError:
            pass
        day += timedelta(days=1)
    if not out:
        raise IceDataError(f"Нет ледовых данных для {point} за {start}—{end}")
    return out
