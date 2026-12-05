"""Агрегатор окна навигации: одна оценка «закроется ли окно в ближайшие h суток и почему».

Не обучается. Берёт прогнозы двух отдельных моделей — маловодья (app/risk, основное решение) и
ледостава (app/ice) — и объединяет их:

    p_окно = 1 − (1 − p_вода)·(1 − p_лёд)

У агрегатора свой порог тревоги (0,30 на 14 сут, 0,53 на 30 сут): риски связаны, поэтому пороги
отдельных моделей к p_окно не подходят. Пороги подобраны честно — для каждого года 2012–2024 только
по прошлым годам (research/rivers-dataset/scripts/experiment_aggregator.py, data/aggregator.json).

Когда лёд не участвует, агрегатор отдаёт модель воды без изменений (те же вероятности, пороги и уровень):
  * флаг ICE_EXPERIMENT_ENABLED выключен;
  * дата вне окна решения ледовой модели (15.08–31.10);
  * для поста или даты нет ледовых признаков.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from ..ice import service as ice
from ..risk import service as water

DATA = Path(__file__).with_name("data")
HORIZONS = (14, 30)
CAUSE_RU = {
    "water": "маловодье",
    "ice": "ледостав",
    "water_and_ice": "маловодье и ледостав",
}


class WindowDataError(LookupError):
    """Нет данных модели воды для поста или даты (без воды агрегатор не работает)."""


@lru_cache(maxsize=1)
def config() -> dict:
    return json.loads((DATA / "aggregator.json").read_text(encoding="utf-8"))


def thresholds() -> dict[int, float]:
    return {int(h): v for h, v in config()["thresholds"].items()}


def ice_enabled() -> bool:
    """Флаг из настроек. В тестах подменяется."""
    from ..config import Settings

    return Settings().ice_experiment_enabled


def in_ice_window(on: date) -> bool:
    w = config()["ice_decision_window"]
    lo, hi = (tuple(int(x) for x in w[k].split("-")) for k in ("from", "to"))
    return lo <= (on.month, on.day) <= hi


def combine(p_water: float, p_ice: float) -> float:
    return 1 - (1 - p_water) * (1 - p_ice)


def level_of(alarm14: bool, alarm30: bool) -> str:
    return "alarm" if alarm14 else "watch" if alarm30 else "normal"


def _ice_or_reason(point: str, on: date, use_ice: bool) -> tuple[dict | None, str]:
    if not use_ice:
        return None, "Модель льда выключена (ICE_EXPERIMENT_ENABLED=false)"
    if not in_ice_window(on):
        return None, "Дата вне окна решения ледовой модели (15.08–31.10): риск ледостава не оценивается"
    try:
        return ice.forecast(point, on), ""
    except ice.IceDataError as exc:
        return None, str(exc)


def forecast(point: str, on: date, version: str = "production", use_ice: bool | None = None) -> dict:
    """Итоговая оценка окна у поста на дату. version — версия модели воды."""
    try:
        w = water.forecast(point, on, version)
    except water.RiskDataError as exc:
        raise WindowDataError(str(exc)) from exc
    use_ice = ice_enabled() if use_ice is None else use_ice
    i, ice_note = _ice_or_reason(point, on, use_ice)

    base = {k: w[k] for k in ("point_id", "river", "name", "as_of")}
    if i is None:
        # Лёд не участвует: ровно модель воды.
        horizons = [{"horizon_days": h["horizon_days"], "probability": h["probability"], "p_water": h["probability"],
                     "p_ice": None, "threshold": h["threshold"], "alarm": h["alarm"], "factors": h["factors"]}
                    for h in w["horizons"]]
        level = w["level"]
        return base | {
            "mode": "water_only", "model_version": w["model_version"],
            "event": "Окно закроется в ближайшие h суток: маловодье (риск ледостава не учтён)",
            "level": level, "cause": "water" if level != "normal" else None,
            "cause_ru": CAUSE_RU["water"] if level != "normal" else None,
            "horizons": horizons, "water": w, "ice": None, "ice_note": ice_note,
        }

    thr = thresholds()
    wh = {h["horizon_days"]: h for h in w["horizons"]}
    ih = {h["horizon_days"]: h for h in i["horizons"]}
    horizons = []
    for h in HORIZONS:
        p = combine(wh[h]["probability"], ih[h]["probability"])
        horizons.append({"horizon_days": h, "probability": round(p, 4), "p_water": wh[h]["probability"],
                         "p_ice": ih[h]["probability"], "threshold": thr[h], "alarm": p >= thr[h],
                         "factors": []})
    level = level_of(horizons[0]["alarm"], horizons[1]["alarm"])
    cause = None
    if level != "normal":
        h = 14 if level == "alarm" else 30
        hit_w, hit_i = wh[h]["alarm"], ih[h]["alarm"]
        cause = "water" if hit_w and not hit_i else "ice" if hit_i and not hit_w else "water_and_ice"
        for item in horizons:
            parts = []
            if cause in ("water", "water_and_ice"):
                parts += [f | {"model": "water"} for f in wh[item["horizon_days"]]["factors"][:3]]
            if cause in ("ice", "water_and_ice"):
                parts += [f | {"model": "ice"} for f in ih[item["horizon_days"]]["factors"][:3]]
            item["factors"] = parts
    return base | {
        "mode": "water_and_ice",
        "model_version": f"{config()['version']} (вода {w['model_version']}; лёд {i['model_version']})",
        "event": config()["event"],
        "level": level, "cause": cause, "cause_ru": CAUSE_RU.get(cause) if cause else None,
        "horizons": horizons, "water": w, "ice": i, "ice_note": "",
    }


def signal(point: str, on: date, version: str = "production", use_ice: bool | None = None) -> dict:
    """Короткая форма для движка и ассистента: без вложенных ответов моделей."""
    f = forecast(point, on, version, use_ice)
    return {k: v for k, v in f.items() if k not in ("water", "ice")}


def timeline(point: str, start: date, end: date, version: str = "production", use_ice: bool | None = None) -> list[dict]:
    use_ice = ice_enabled() if use_ice is None else use_ice
    out, day = [], start
    while day <= end:
        try:
            f = forecast(point, day, version, use_ice)
            h14, h30 = f["horizons"]
            out.append({"date": f["as_of"], "mode": f["mode"], "level": f["level"], "cause": f["cause"],
                        "p14": h14["probability"], "p30": h30["probability"],
                        "p14_water": h14["p_water"], "p14_ice": h14["p_ice"],
                        "p30_water": h30["p_water"], "p30_ice": h30["p_ice"]})
        except WindowDataError:
            pass
        day += timedelta(days=1)
    if not out:
        raise WindowDataError(f"Нет данных для {point} за {start}—{end}")
    return out


def points() -> list[dict]:
    ice_points = {p["point_id"]: p for p in ice.points()}
    return [p | {"ice_available": p["point_id"] in ice_points,
                 "has_ice_observations": ice_points.get(p["point_id"], {}).get("has_ice_observations", False)}
            for p in water.points()]


def scenario_yana_indigirka_2026() -> dict:
    """Ретроспектива Яна и Индигирка 2026 (research/rivers-dataset/scripts/replay_yana_indigirka_2026.py)."""
    result = json.loads((DATA / "yana_indigirka_2026_replay.json").read_text(encoding="utf-8"))
    result["logistics"] = json.loads((DATA / "yana_indigirka_2026_logistics.json").read_text(encoding="utf-8"))
    return result
