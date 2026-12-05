"""Бизнес-метрика модуля: экономия против «как сейчас» и доля поставок в срок.

Метрики моделей не складываются напрямую. Цепочка: модели → агрегатор (POD, FAR сигнала
«окно закроется в 14 суток», честный порог по прошлым годам) → решения диспетчера → рубли.

    E = s·POD·r·(L − C) − s·POD·FAR/(1 − FAR)·r·C        [₽ на тонну груза коридора за сезон]
    В срок = 1 − s·(1 − POD·r)
    Окупаемость подписки = подписка / E                     [т груза в год]

s — доля груза, у которого окно закрывается; r — доля тревог, по которым удаётся манёвр;
L — потери при неожиданном закрытии окна; C — стоимость мер заранее. Все — допущения (ТЗ допускает
синтетику), POD и FAR — из model/aggregator_metrics.csv.
Финансовый риск входит в ту же формулу: поставки без контракта/оплаты добавляются к s, для них POD ≈ 1.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "model"
SUBSCRIPTION_RUB = 2_400_000          # подписка на модуль, ₽/год (слайд «Монетизация»)
SIGNAL = "агрегатор p_окно, честный порог по прошлым годам (2012–2024)"

SCENARIOS = {
    "базовый": {"posts": "основные посты", "s": 0.15, "r": 0.6, "L": 182_000, "C": 6_000,
                "note": "s: по ТЗ по топливу в Якутии довезено 85%; L: экстренная авиация 200 тыс. − река 18 тыс. ₽/т"},
    "осторожный": {"posts": "все 7 постов", "s": 0.10, "r": 0.35, "L": 107_000, "C": 6_000,
                   "note": "посты с переносом модели воды; половина груза при срыве уходит на зимник"},
}


def main() -> None:
    agg = pd.read_csv(OUT / "aggregator_metrics.csv")
    rows = []
    for name, sc in SCENARIOS.items():
        m = agg[(agg.h == 14) & (agg["посты"] == sc["posts"]) & (agg["сигнал"] == SIGNAL)].iloc[0]
        pod, far = float(m.POD), float(m.FAR)
        saved = sc["s"] * pod * sc["r"] * (sc["L"] - sc["C"])
        false_cost = sc["s"] * pod * far / (1 - far) * sc["r"] * sc["C"]
        e = saved - false_cost
        rows.append({"сценарий": name, "POD": pod, "FAR": far, "s": sc["s"], "r": sc["r"],
                     "L_руб_т": sc["L"], "C_руб_т": sc["C"],
                     "экономия_руб_на_т": round(e), "экономия_млн_руб_на_10000_т": round(e * 10_000 / 1e6, 1),
                     "в_срок_было": round(1 - sc["s"], 3), "в_срок_с_модулем": round(1 - sc["s"] * (1 - pod * sc["r"]), 3),
                     "окупаемость_подписки_т_в_год": round(SUBSCRIPTION_RUB / e), "допущения": sc["note"]})
    R = pd.DataFrame(rows)
    print(R.drop(columns="допущения").to_string(index=False))
    R.to_csv(OUT / "business_metric.csv", index=False)
    json.dump({"formula": "E = s·POD·r·(L−C) − s·POD·FAR/(1−FAR)·r·C", "subscription_rub": SUBSCRIPTION_RUB,
               "scenarios": R.to_dict(orient="records")}, open(OUT / "business_metric.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
