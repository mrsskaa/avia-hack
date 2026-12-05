from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import Connection, select
from sqlalchemy.exc import OperationalError, TimeoutError

from ..errors import ErrorResponse
from .models import corridors, navigation_records, nodes, segments, sources
from .schemas import CorridorDetail, CorridorSummary

router = APIRouter(
    prefix="/api/v1/corridors",
    tags=["corridors"],
    responses={503: {"model": ErrorResponse}},
)


def catalog_connection(request: Request) -> Iterator[Connection]:
    try:
        with request.app.state.engine.connect() as connection:
            yield connection.execution_options(isolation_level="REPEATABLE READ")
    except (OperationalError, TimeoutError) as exc:
        raise HTTPException(503, "Catalog database unavailable") from exc


CatalogConnection = Annotated[Connection, Depends(catalog_connection, scope="function")]


@router.get("", response_model=list[CorridorSummary])
def list_corridors(connection: CatalogConnection):
    return connection.execute(
        select(corridors.c.id, corridors.c.name).order_by(corridors.c.id)
    ).mappings().all()


@router.get(
    "/{corridor_id}", response_model=CorridorDetail, responses={404: {"model": ErrorResponse}}
)
def get_corridor(corridor_id: str, connection: CatalogConnection):
    corridor = connection.execute(
        select(corridors).where(corridors.c.id == corridor_id)
    ).mappings().one_or_none()
    if corridor is None:
        raise HTTPException(404, "Corridor not found")

    route_nodes = connection.execute(
        select(nodes).where(nodes.c.corridor_id == corridor_id).order_by(nodes.c.position)
    ).mappings().all()
    route_segments = connection.execute(
        select(segments).where(segments.c.corridor_id == corridor_id).order_by(segments.c.position)
    ).mappings().all()
    records = connection.execute(
        select(navigation_records)
        .join(segments)
        .where(navigation_records.c.corridor_id == corridor_id)
        .order_by(segments.c.position, navigation_records.c.starts_on, navigation_records.c.id)
    ).mappings().all()
    source_ids = {corridor["source_id"]}
    source_ids.update(row["source_id"] for row in [*route_nodes, *route_segments, *records])
    references = connection.execute(
        select(sources).where(sources.c.id.in_(source_ids)).order_by(sources.c.id)
    ).mappings()

    return {
        **corridor,
        "nodes": route_nodes,
        "segments": route_segments,
        "navigation_records": records,
        "sources": {row["id"]: row for row in references},
    }
