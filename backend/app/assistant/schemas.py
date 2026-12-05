from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: Text


class AskRequest(BaseModel):
    shipment_id: Identifier
    question: Question
    calculation_id: Identifier | None = None
    history: list[HistoryMessage] = Field(default_factory=list, max_length=6)


class Fact(BaseModel):
    label: str
    value: str
    source: str


class AskResponse(BaseModel):
    answer: str
    facts: list[Fact]
    tools_used: list[str]
    mode: Literal["llm", "fallback"]


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["shift", "underload", "vessel"]
    days: int | None = Field(default=None, ge=-60, le=60, strict=True)
    tonnes: float | None = Field(default=None, gt=0, le=1_000_000, allow_inf_nan=False)
    vessel_id: Identifier | None = None
