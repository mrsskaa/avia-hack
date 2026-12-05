from datetime import date
from typing import Literal

from pydantic import BaseModel


class CorridorSummary(BaseModel):
    id: str
    name: str


class CatalogSource(BaseModel):
    publisher: str
    title: str
    url: str
    document_date: date | None


class CorridorNode(BaseModel):
    id: str
    name: str
    position: int
    source_id: str


class CorridorSegment(BaseModel):
    id: str
    from_node_id: str
    to_node_id: str
    position: int
    waterway: str
    length_km: int | None
    source_id: str


class NavigationRecord(BaseModel):
    id: str
    segment_id: str
    kind: Literal[
        "planned_channel_depth", "draft_restriction", "navigation_marking_closed"
    ]
    starts_on: date
    ends_on: date | None
    depth_cm: int | None
    max_draft_cm: int | None
    note: str
    source_id: str
    source_reference: str


class CorridorDetail(CorridorSummary):
    source_id: str
    nodes: list[CorridorNode]
    segments: list[CorridorSegment]
    navigation_records: list[NavigationRecord]
    sources: dict[str, CatalogSource]
