import hashlib
import secrets
import uuid
from collections.abc import Iterator
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import Connection, delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import OperationalError, TimeoutError

from ..errors import ErrorResponse
from . import service
from .context import CorridorContext, decision_moment, load_context
from .forecast import ForecastRequest
from .models import calculation_variants, calculations, scenarios, shipments
from .schemas import (
    CalculationOut,
    CalculationRequest,
    ForecastOut,
    Network,
    ScenarioCreate,
    ScenarioOut,
    ShipmentDetail,
    ShipmentForecast,
    ShipmentSummary,
)

DEFAULT_AS_OF = date(2026, 8, 5)

router = APIRouter(prefix="/api/v1", responses={503: {"model": ErrorResponse, "description": "База данных недоступна"}})


def db_connection(request: Request) -> Iterator[Connection]:
    try:
        with request.app.state.engine.begin() as connection:
            yield connection
    except (OperationalError, TimeoutError) as exc:
        raise HTTPException(503, "Operations database unavailable") from exc


Db = Annotated[Connection, Depends(db_connection, scope="function")]
AsOf = Annotated[date, Query(description="Дата среза. Учитываются только события и прогнозы, известные к 06:00 по Якутску", examples=["2026-08-05"])]
CorridorId = Annotated[str, Query(description="Коридор", examples=["yana"])]


def corridor_context(conn: Connection, corridor_id: str) -> CorridorContext:
    ctx = load_context(conn, corridor_id)
    if ctx is None:
        raise HTTPException(404, f"Corridor {corridor_id} has no operational data")
    return ctx


def shipment_context(conn: Connection, shipment_id: str) -> CorridorContext:
    corridor_id = conn.execute(select(shipments.c.corridor_id).where(shipments.c.id == shipment_id)).scalar_one_or_none()
    if corridor_id is None:
        raise HTTPException(404, "Shipment not found")
    return corridor_context(conn, corridor_id)


@router.get("/corridors/{corridor_id}/network", response_model=Network, tags=["network"], responses={404: {"model": ErrorResponse}})
def get_network(corridor_id: str, conn: Db):
    """Узлы с координатами и плечи маршрута с геометрией [lat, lng] по направлению движения."""
    return service.network(corridor_context(conn, corridor_id))


@router.get("/shipments", response_model=list[ShipmentSummary], tags=["shipments"], responses={404: {"model": ErrorResponse}})
def list_shipments(conn: Db, corridor_id: CorridorId = "yana", as_of: AsOf = DEFAULT_AS_OF):
    """Поставки коридора со статусом по исходному плану на дату среза. Пустой список — в коридоре нет поставок."""
    ctx = corridor_context(conn, corridor_id)
    return [service.summary(ctx, sid, as_of) for sid in sorted(ctx.shipments)]


@router.get("/shipments/{shipment_id}", response_model=ShipmentDetail, tags=["shipments"], responses={404: {"model": ErrorResponse}})
def get_shipment(shipment_id: str, conn: Db, as_of: AsOf = DEFAULT_AS_OF):
    ctx = shipment_context(conn, shipment_id)
    return service.summary(ctx, shipment_id, as_of, detail=True)


@router.get("/shipments/{shipment_id}/forecast", response_model=ShipmentForecast, tags=["forecast"], responses={404: {"model": ErrorResponse}})
def get_shipment_forecast(shipment_id: str, conn: Db, as_of: AsOf = DEFAULT_AS_OF):
    """Прогноз глубины по лимитирующему плечу поставки. segments пуст, если на маршруте нет проверяемых участков."""
    ctx = shipment_context(conn, shipment_id)
    return service.shipment_forecast(ctx, shipment_id, as_of)


@router.get("/forecasts", response_model=ForecastOut, tags=["forecast"], responses={404: {"model": ErrorResponse}})
def get_forecast(
    conn: Db,
    segment_id: Annotated[str, Query(examples=["yana-bar"])],
    corridor_id: CorridorId = "yana",
    as_of: AsOf = DEFAULT_AS_OF,
    horizon_days: Annotated[int, Query(ge=1, le=120, description="Горизонт, дни")] = 60,
):
    """Сырой ответ ForecastProvider: тот же контракт должна выдавать модель ML-команды.

    availability: ok — есть ряд; no_data — нет ни измерений, ни прогноза; needs_mapping — есть уровень на посту,
    но нет привязки к глубине участка.
    """
    ctx = corridor_context(conn, corridor_id)
    fc = ctx.provider.get(ForecastRequest(corridor_id, segment_id, decision_moment(as_of), horizon_days))
    return service.forecast_payload(fc)


@router.post(
    "/calculations",
    response_model=CalculationOut,
    status_code=201,
    tags=["calculations"],
    responses={200: {"model": CalculationOut, "description": "Расчёт на тех же входах уже есть"}, 404: {"model": ErrorResponse}},
)
def create_calculation(body: CalculationRequest, conn: Db, response: Response):
    """Синхронный расчёт корректировок. Повтор на тех же входах возвращает сохранённый расчёт с тем же id."""
    ctx = shipment_context(conn, body.shipment_id)
    out, created = service.create_calculation(conn, ctx, body.shipment_id, body.as_of)
    if not created:
        response.status_code = 200
    return out


@router.get("/calculations/{calculation_id}", response_model=CalculationOut, tags=["calculations"], responses={404: {"model": ErrorResponse}})
def get_calculation(calculation_id: str, conn: Db):
    row = conn.execute(select(calculations).where(calculations.c.id == calculation_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Calculation not found")
    return service.calculation_out(conn, row)


_OWNER_COOKIE = "northway_scenario_owner"


def _owner(request: Request, response: Response | None = None) -> str | None:
    token = request.cookies.get(_OWNER_COOKIE)
    if not token or len(token) != 64 or any(c not in "0123456789abcdef" for c in token):
        if response is None:
            return None
        token = secrets.token_hex(32)
        response.set_cookie(_OWNER_COOKIE, token, max_age=31536000, path="/api/v1/scenarios",
                            httponly=True, samesite="strict", secure=request.url.scheme == "https")
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def _scenario_out(conn: Connection, row, owner: str) -> dict:
    as_of = conn.execute(select(calculations.c.as_of).where(calculations.c.id == row["calculation_id"])).scalar_one()
    return service.scenario_row_out(row, as_of) | {"can_delete": row["owner_hash"] == owner}


@router.get("/scenarios", response_model=list[ScenarioOut], tags=["scenarios"])
def list_scenarios(conn: Db, request: Request, response: Response, shipment_id: str | None = None):
    owner = _owner(request, response)
    response.headers["Cache-Control"] = "private, no-store"
    stmt = select(scenarios).order_by(scenarios.c.created_at.desc(), scenarios.c.id)
    if shipment_id:
        stmt = stmt.where(scenarios.c.shipment_id == shipment_id)
    return [_scenario_out(conn, r, owner) for r in conn.execute(stmt).mappings().all()]


@router.post(
    "/scenarios",
    response_model=ScenarioOut,
    status_code=201,
    tags=["scenarios"],
    responses={200: {"model": ScenarioOut, "description": "Такой сценарий уже сохранён"}, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def create_scenario(body: ScenarioCreate, conn: Db, request: Request, response: Response):
    """Сохраняет вариант расчёта. Не отправляет распоряжений и не меняет план. Повторное нажатие не создаёт дубликат."""
    calc = conn.execute(select(calculations).where(calculations.c.id == body.calculation_id)).mappings().one_or_none()
    if calc is None:
        raise HTTPException(404, "Calculation not found")
    variant = conn.execute(
        select(calculation_variants.c.payload).where(
            calculation_variants.c.calculation_id == body.calculation_id, calculation_variants.c.id == body.variant_id
        )
    ).scalar_one_or_none()
    if variant is None:
        raise HTTPException(422, "Variant does not belong to this calculation")
    if variant["is_base"]:
        raise HTTPException(422, "The base plan cannot be saved as a scenario")
    owner = _owner(request, response)
    inserted = conn.execute(
        insert(scenarios)
        .values(
            id=str(uuid.uuid4()),
            owner_hash=owner,
            calculation_id=body.calculation_id,
            variant_id=body.variant_id,
            shipment_id=calc["shipment_id"],
            name=f"{calc['shipment_id']} · {variant['title']}",
        )
        .on_conflict_do_nothing(constraint="uq_scenarios_owner_variant")
        .returning(scenarios.c.id)
    ).first()
    if not inserted:
        response.status_code = 200
    row = conn.execute(
        select(scenarios).where(scenarios.c.owner_hash == owner, scenarios.c.calculation_id == body.calculation_id,
                                scenarios.c.variant_id == body.variant_id)
    ).mappings().one()
    return _scenario_out(conn, row, owner)


@router.delete("/scenarios/{scenario_id}", status_code=204, tags=["scenarios"], responses={404: {"model": ErrorResponse}})
def delete_scenario(scenario_id: str, conn: Db, request: Request):
    owner = _owner(request)
    if owner is None:
        raise HTTPException(404, "Scenario not found")
    deleted = conn.execute(delete(scenarios).where(scenarios.c.id == scenario_id, scenarios.c.owner_hash == owner)
                           .returning(scenarios.c.id)).first()
    if not deleted:
        raise HTTPException(404, "Scenario not found")
    return Response(status_code=204)
