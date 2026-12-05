"""Эндпоинты экспериментальной модели льда. Работают, только если ICE_EXPERIMENT_ENABLED=true."""

from datetime import date

from fastapi import APIRouter, HTTPException, Request

from ..config import Settings
from ..errors import ErrorResponse
from . import service

router = APIRouter(prefix="/api/v1/ice", tags=["ice (experimental)"], responses={404: {"model": ErrorResponse}})


def ensure_enabled(request: Request) -> None:
    settings = getattr(request.app.state, "settings", None) or Settings()
    if not settings.ice_experiment_enabled:
        raise HTTPException(404, "Экспериментальная модель льда выключена (ICE_EXPERIMENT_ENABLED=false)")


@router.get("/model", summary="Версия модели льда, признаки, пороги и метрики проверки")
def get_model(request: Request) -> dict:
    ensure_enabled(request)
    m = service.model()
    return {k: m[k] for k in ("version", "status", "event", "decision_window", "labels_points", "validation")} | {
        "horizons": {h: {"alarm_threshold": v["alarm_threshold"], "features": len(v["features"])} for h, v in m["models"].items()}}


@router.get("/points", summary="Посты и наличие спутниковых наблюдений льда")
def get_points(request: Request) -> list[dict]:
    ensure_enabled(request)
    return service.points()


@router.get("/forecast", summary="Вероятность ледостава на 14 и 30 суток, уровень сигнала и факторы")
def get_forecast(request: Request, point_id: str, as_of: date) -> dict:
    ensure_enabled(request)
    try:
        return service.forecast(point_id, as_of)
    except service.IceDataError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/timeline", summary="Суточный ряд вероятностей ледостава")
def get_timeline(request: Request, point_id: str, date_from: date, date_to: date) -> list[dict]:
    ensure_enabled(request)
    if date_to < date_from or (date_to - date_from).days > 366:
        raise HTTPException(422, "Период от 1 до 366 суток")
    try:
        return service.timeline(point_id, date_from, date_to)
    except service.IceDataError as exc:
        raise HTTPException(404, str(exc)) from exc
