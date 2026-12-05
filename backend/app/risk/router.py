from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query

from ..errors import ErrorResponse
from . import service

router = APIRouter(prefix="/api/v1/risk", tags=["risk"], responses={404: {"model": ErrorResponse}})
Version = Annotated[Literal["production", "until_2025"], Query(description="production — обучена до 30.11.2026; until_2025 — не видела 2026 год (для ретроспективы)")]


@router.get("/model", summary="Версия модели, признаки, пороги и метрики валидации")
def get_model() -> dict:
    m = service.model()
    return {
        "version": m["version"], "event": m["event"], "q_nav_rule": m["q_nav_rule"], "q_nav_m3s": m["q_nav_m3s"],
        "horizons": {h: {"alarm_threshold": v["alarm_threshold"], "trained_until": v["trained_until"],
                         "features": len(v["features"])} for h, v in m["models"]["production"].items()},
        "validation": service.metrics(),
    }


@router.get("/points", summary="Гидропосты и пороги проходимости")
def get_points() -> list[dict]:
    return service.points()


@router.get("/forecast", summary="Вероятность маловодья на 14 и 30 суток, уровень сигнала и объяснение")
def get_forecast(point_id: str, as_of: date, version: Version = "production") -> dict:
    try:
        return service.forecast(point_id, as_of, version)
    except service.RiskDataError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/timeline", summary="Суточный ряд: расход, порог, вероятности и уровень сигнала")
def get_timeline(point_id: str, date_from: date, date_to: date, version: Version = "production") -> list[dict]:
    if (date_to - date_from).days > 366 or date_to < date_from:
        raise HTTPException(422, "Период от 1 до 366 суток")
    try:
        return service.timeline(point_id, date_from, date_to, version)
    except service.RiskDataError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/scenarios/tura-2026", summary="Ретроспектива Тура 2026: как было и как с модулем (логистика синтетическая)")
def get_tura_2026() -> dict:
    return service.scenario_tura_2026()
