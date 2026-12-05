"""Эндпоинты агрегатора окна навигации (/api/v1/window).

Работают всегда. При выключенном ICE_EXPERIMENT_ENABLED отдают модель воды без изменений (mode=water_only),
при включённом — объединённую оценку воды и льда (mode=water_and_ice) там, где есть ледовые признаки.
"""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request

from ..config import Settings
from ..errors import ErrorResponse
from . import service

router = APIRouter(prefix="/api/v1/window", tags=["window"], responses={404: {"model": ErrorResponse}})
Version = Annotated[Literal["production", "until_2025"], Query(description="Версия модели воды")]


def ice_on(request: Request) -> bool:
    settings = getattr(request.app.state, "settings", None) or Settings()
    return settings.ice_experiment_enabled


@router.get("/model", summary="Формула агрегатора, пороги, режим и метрики совместной проверки")
def get_model(request: Request) -> dict:
    c = service.config()
    return {k: c[k] for k in ("version", "formula", "event", "ice_decision_window", "thresholds", "threshold_rule", "validation")} | {
        "ice_enabled": ice_on(request)}


@router.get("/points", summary="Посты: где есть модель воды и где подключается лёд")
def get_points() -> list[dict]:
    return service.points()


@router.get("/forecast", summary="Закроется ли окно в ближайшие 14 / 30 суток, уровень и причина")
def get_forecast(request: Request, point_id: str, as_of: date, version: Version = "production") -> dict:
    try:
        return service.forecast(point_id, as_of, version, use_ice=ice_on(request))
    except service.WindowDataError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/timeline", summary="Суточный ряд: p_окно, вклад воды и льда, уровень и причина")
def get_timeline(request: Request, point_id: str, date_from: date, date_to: date, version: Version = "production") -> list[dict]:
    if date_to < date_from or (date_to - date_from).days > 366:
        raise HTTPException(422, "Период от 1 до 366 суток")
    try:
        return service.timeline(point_id, date_from, date_to, version, use_ice=ice_on(request))
    except service.WindowDataError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/scenarios/yana-indigirka-2026",
            summary="Ретроспектива Яна и Индигирка 2026: как было и как с модулем (итог сезона реальный, логистика синтетическая)")
def get_yana_indigirka_2026() -> dict:
    return service.scenario_yana_indigirka_2026()
