import asyncio
import json
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient

from app.assistant import router
from app.assistant.schemas import AskRequest, Change
from app.assistant.service import AssistantService, MAX_STEPS
from app.assistant.tools import ShipmentTools
from app.config import Settings
from app.main import app
from helpers import toy_context, yana_context


class FakeLLM:
    def __init__(self, *messages):
        self.messages = messages
        self.calls = []

    async def complete(self, messages, tools):
        self.calls.append((list(messages), tools))
        return self.messages[min(len(self.calls) - 1, len(self.messages) - 1)]


def tool_call(name, arguments=None):
    return {"tool_calls": [
        {"id": "call_" + name, "type": "function",
         "function": {"name": name, "arguments": json.dumps(arguments or {})}},
    ]}


def final(*evidence, **extra):
    return {"content": json.dumps({"intent": "explain", "evidence_ids": list(evidence), **extra})}


def ask(client, tools, question="Почему эта поставка под риском?", **kwargs):
    body = AskRequest(shipment_id=tools.shipment_id, question=question, **kwargs)
    return asyncio.run(AssistantService(client, 30).ask(body, tools))


@pytest.fixture(scope="module")
def yana():
    return yana_context()


def test_llm_calls_forecast_and_uses_only_tool_evidence(yana):
    tools = ShipmentTools(yana, "NH-014", date(2026, 8, 5))
    client = FakeLLM(tool_call("get_forecast"), final("get_forecast.signal_0", invented_answer="999999 ₽"))
    out = ask(client, tools, "Что показывает ML-прогноз маловодья?")
    assert out.mode == "llm"
    assert out.tools_used == ["get_forecast", "get_assumptions"]
    assert "999999" not in out.answer
    assert out.facts and all(fact.value in out.answer for fact in out.facts)
    tool_message = client.calls[1][0][-1]
    assert tool_message["role"] == "tool"
    assert "get_forecast.signal_0" in tool_message["content"]


@pytest.mark.parametrize("fence", ["", "json"])
def test_fenced_json_stays_in_llm_mode(yana, fence):
    content = final("get_shipment.status")["content"]
    client = FakeLLM(tool_call("get_shipment"), {"content": f"```{fence}\n{content}\n```"})
    out = ask(client, ShipmentTools(yana, "NH-014", date(2026, 8, 5)))
    assert out.mode == "llm"
    assert "292 см" in out.answer


def test_risk_answer_uses_local_depth_and_keeps_normal_signal_separate(yana):
    tools = ShipmentTools(yana, "NH-014", date(2026, 8, 5))
    client = FakeLLM(tool_call("get_forecast"), final("get_forecast.depth_0"))
    for engine in (client, None):
        out = ask(engine, tools)
        assert "Бар Яны" in out.answer
        assert "292 см" in out.answer and "300 см" in out.answer
        assert "Усть-Куйга" not in out.answer and "%" not in out.answer
        assert out.answer.endswith("Часть данных синтетическая.")
        assert len(out.answer.split(". ")) == 2
    explicit = ask(None, tools, "Какой ML-риск маловодья?")
    assert "на гидропосту" in explicit.answer and "Усть-Куйга" in explicit.answer
    assert "0,04 %" in explicit.answer


def test_variant_dates_and_costs_use_display_format(yana):
    out = ask(None, ShipmentTools(yana, "NH-014", date(2026, 8, 5)), "Почему этот вариант лучше?")
    assert "11,5 млн ₽" in out.answer and "15.08" in out.answer
    assert {"11,5 млн ₽", "15.08", "3 200 т"} <= {fact.value for fact in out.facts}
    assert "2026-08-15" not in out.answer and "11480000" not in out.answer


def test_fabricated_fact_id_forces_fallback(yana):
    client = FakeLLM(tool_call("get_shipment"), final("get_shipment.invented_999999"))
    out = ask(client, ShipmentTools(yana, "NH-014", date(2026, 8, 5)))
    assert out.mode == "fallback"
    assert "999999" not in out.answer


def test_no_key_returns_http_200_and_calculates_without_storage(monkeypatch, yana):
    monkeypatch.setattr(app.state, "settings", Settings(llm_api_key=None), raising=False)
    monkeypatch.setattr(
        router, "load_tools",
        lambda req, body, as_of, variant: ShipmentTools(yana, body.shipment_id, as_of, selected_variant=variant),
    )
    http = TestClient(app)
    out = http.post("/api/v1/assistant/ask?as_of=2026-08-05", json={
        "shipment_id": "NH-014", "question": "Что если отправить на неделю позже?",
    })
    assert out.status_code == 200
    payload = out.json()
    assert payload["mode"] == "fallback"
    assert "what_if" in payload["tools_used"]
    assert "25.08" in {fact["value"] for fact in payload["facts"]}
    assert "0 т" in {fact["value"] for fact in payload["facts"]}
    too_long = http.post("/api/v1/assistant/ask", json={"shipment_id": "NH-014", "question": "а" * 501})
    assert too_long.status_code == 422


def test_insufficient_data_is_reported_even_if_llm_omits_it(yana):
    tools = ShipmentTools(yana, "NH-014", date(2026, 8, 5))
    tools.saved = {"result_status": "insufficient_data", "reason": "Нет прогноза", "variants": []}
    out = ask(FakeLLM(tool_call("get_shipment"), final("get_shipment.status")), tools)
    assert out.mode == "llm"
    assert "недостаточно данных" in out.answer
    assert "Нет прогноза" in out.answer


def test_step_limit_falls_back(yana):
    client = FakeLLM(tool_call("get_shipment"))
    out = ask(client, ShipmentTools(yana, "NH-014", date(2026, 8, 5)))
    assert out.mode == "fallback"
    assert len(client.calls) == MAX_STEPS
    assert client.calls[-1][1] == []


def test_llm_failure_falls_back(yana):
    class Unavailable:
        async def complete(self, messages, tools):
            raise httpx.ReadTimeout("test")

    out = ask(Unavailable(), ShipmentTools(yana, "NH-014", date(2026, 8, 5)))
    assert out.mode == "fallback"
    assert "get_shipment" in out.tools_used


def test_model_cannot_change_requested_delay():
    tools = ShipmentTools(toy_context(), "T-1", date(2030, 7, 1))
    client = FakeLLM(
        tool_call("what_if", {"change": {"kind": "shift", "days": 28}}),
        final("what_if.what_if_result"),
    )
    out = ask(client, tools, "Что если отправить на неделю позже?")
    assert out.mode == "llm"
    assert "09.07" in {fact.value for fact in out.facts}
    assert tools.inp.shipment.plan[0].depart_on == date(2030, 7, 2)


def test_underload_reports_unplanned_residual_without_changing_original():
    tools = ShipmentTools(toy_context(), "T-1", date(2030, 7, 1))
    notes, result = tools.what_if(Change(kind="underload", tonnes=300))
    assert "доставка остального груза не рассчитана" in notes.text
    assert "300 т" in result.text
    assert tools.inp.shipment.volume_t == 1000


def test_vessel_replacement_uses_existing_engine_candidates(yana):
    tools = ShipmentTools(yana, "NH-014", date(2026, 8, 5))
    candidate = next(v for v in tools.calculation["variants"] if v["template"] == "vessel")
    result = tools.what_if(Change(kind="vessel", vessel_id=candidate["id"].removeprefix("vessel-")))
    assert result[0].id == "what_if_result"
    unknown = tools.what_if(Change(kind="vessel", vessel_id="nonexistent"))
    assert unknown[0].id == "what_if_unavailable"
