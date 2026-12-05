import asyncio
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.exc import OperationalError, TimeoutError as DatabaseTimeout

from ..operations.models import calculations
from ..operations.router import DEFAULT_AS_OF, shipment_context
from ..operations.service import calculation_out
from .llm import build_client
from .schemas import AskRequest, AskResponse
from .service import AssistantService
from .tools import ShipmentTools

router = APIRouter(prefix="/api/v1/assistant", tags=["assistant"])


def load_tools(request: Request, body: AskRequest, as_of: date | None, variant_id: str | None) -> ShipmentTools:
    try:
        with request.app.state.engine.connect() as conn:
            ctx = shipment_context(conn, body.shipment_id)
            saved = None
            if body.calculation_id:
                row = conn.execute(select(calculations).where(
                    calculations.c.id == body.calculation_id,
                    calculations.c.shipment_id == body.shipment_id,
                )).mappings().one_or_none()
                if row is None:
                    raise HTTPException(404, "Расчёт для выбранной поставки не найден")
                if as_of is not None and as_of != row["as_of"]:
                    raise HTTPException(422, "Дата расчёта не совпадает с датой поставки")
                as_of = row["as_of"]
                saved = calculation_out(conn, row)
    except (OperationalError, DatabaseTimeout) as exc:
        raise HTTPException(503, "Данные поставки недоступны") from exc
    return ShipmentTools(ctx, body.shipment_id, as_of or DEFAULT_AS_OF, saved, variant_id)


@router.post("/ask", response_model=AskResponse)
async def ask(
    body: AskRequest,
    request: Request,
    as_of: Annotated[date | None, Query(description="Дата среза поставки")] = None,
    variant_id: Annotated[str | None, Query(max_length=100, description="Выбранный вариант")] = None,
) -> AskResponse:
    """Объяснение и пробный расчёт по одной поставке без записи в базу."""
    settings = request.app.state.settings
    try:
        async with asyncio.timeout(30):
            tools = await asyncio.to_thread(load_tools, request, body, as_of, variant_id)
            service = AssistantService(build_client(settings), settings.llm_timeout_s)
            return await service.ask(body, tools)
    except TimeoutError:
        return AskResponse(
            answer="Не удалось получить данные расчёта вовремя. Повтори вопрос по этой поставке.",
            facts=[], tools_used=[], mode="fallback",
        )
