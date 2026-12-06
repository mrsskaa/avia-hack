"""Финансовое правило: успеет ли груз к отгрузке по контракту и оплате.

Не ML, а правило. Вход — статус контракта, оплаты и задолженности по поставке (в демо — синтетика,
в продакшене — ЕИС закупок через «Интеграции» ФГИС). Выход — дата готовности груза к отгрузке и
ожидаемый сдвиг отгрузки относительно плана. Что сдвиг значит для поставки (опоздание к сроку,
выход за навигацию, попадание в закрытие окна по ML), проверяет движок (app/operations/engine.py).

Данные учитываются только с даты known_on: расчёт на прошлую дату не видит будущих статусов.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("data")
SOURCE_NOTE = "Финансовые статусы — синтетика демо; в продакшене — ЕИС закупок"


@lru_cache(maxsize=8)
def corridor_data(corridor_id: str) -> dict | None:
    path = DATA / f"{corridor_id}-finance.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def record(corridor_id: str, shipment_id: str, as_of: date) -> dict | None:
    """Запись по поставке, известная на дату решения. None — данных нет."""
    data = corridor_data(corridor_id)
    if not data:
        return None
    r = data["shipments"].get(shipment_id)
    if r is None or date.fromisoformat(r["known_on"]) > as_of:
        return None
    visible = dict(r)
    for field, event in (("contract", "signed_on"), ("payment", "paid_on")):
        details = dict(r.get(field) or {})
        occurred = _d(details.get(event))
        if occurred and occurred > as_of:
            del details[event]
            details["status"] = "pending"
            visible[field] = details
    return visible | {"norms": data["norms"], "source": data["source"]}


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def issues(r: dict, as_of: date) -> list[dict]:
    """Финансовые препятствия к отгрузке и дата, когда груз будет готов после каждого."""
    norms, out = r["norms"], []
    c = r.get("contract") or {}
    if c.get("status") != "signed":
        expected = _d(c.get("expected_on"))
        ready = expected + timedelta(days=norms["contract_to_loading_days"]) if expected else None
        out.append({"kind": "contract", "label": "Контракт не заключён", "expected_on": expected, "ready_on": ready})
    p = r.get("payment") or {}
    if p.get("status") not in (None, "paid"):
        expected = _d(p.get("expected_on"))
        due = _d(p.get("due_on"))
        if p["status"] == "overdue" or (due and due < as_of):
            label = "Оплата просрочена" + (f" (срок {due.strftime('%d.%m')})" if due else "")
        else:
            label = "Оплата ещё не поступила"
        ready = expected + timedelta(days=norms["payment_to_loading_days"]) if expected else None
        out.append({"kind": "payment", "label": label, "expected_on": expected, "ready_on": ready})
    debt = r.get("debt") or {}
    if debt.get("amount_rub", 0) > 0:
        expected = _d(debt.get("expected_repaid_on"))
        ready = expected + timedelta(days=norms["payment_to_loading_days"]) if expected else None
        out.append({"kind": "debt", "label": f"Задолженность перед перевозчиком {debt['amount_rub']:,.0f} ₽".replace(",", " "),
                    "expected_on": expected, "ready_on": ready})
    return out


def assess(r: dict, as_of: date, planned_depart_on: date | None) -> dict:
    """Сдвиг отгрузки из-за финансов. status: ok | shift | blocked (дата готовности неизвестна)."""
    found = issues(r, as_of)
    if not found:
        return {"status": "ok", "issues": [], "ready_on": None, "planned_depart_on": planned_depart_on,
                "shift_days": 0, "note": r.get("note", ""), "source": SOURCE_NOTE}
    if any(i["ready_on"] is None for i in found):
        return {"status": "blocked", "issues": found, "ready_on": None, "planned_depart_on": planned_depart_on,
                "shift_days": None, "note": r.get("note", ""), "source": SOURCE_NOTE}
    ready = max(i["ready_on"] for i in found)
    base = planned_depart_on or as_of
    return {"status": "shift", "issues": found, "ready_on": ready, "planned_depart_on": planned_depart_on,
            "shift_days": max(0, (ready - base).days), "note": r.get("note", ""), "source": SOURCE_NOTE}
