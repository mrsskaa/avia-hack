"""Ретроспектива «Нижняя Тунгуска — Тура, навигация 2026»: как было и как с модулем.

Гидрология РЕАЛЬНАЯ (GloFAS v4 + ERA5). Модель — model/risk_model.json, версия until_2025
(обучена до 30.11.2025, 2026 год не видела). Событие то же, что у модели: расход у Туры ниже
порога проходимости Q_nav (5-й процентиль июль–сентябрь 1997–2015, задан заранее, не подогнан).
Логистика СИНТЕТИЧЕСКАЯ: поставки, флот, тарифы помечены assumption=true (допускается ТЗ).

Уровни сигнала:
  «внимание» — вероятность события в ближайшие 30 суток ≥ порога h=30;
  «тревога»  — вероятность события в ближайшие 14 суток ≥ порога h=14.
Пороги подобраны на 2016–2025 по CSI, 2026 в подборе не участвовал.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.load(open(ROOT / "model/risk_model.json", encoding="utf-8"))
SYN = ROOT / "data/synthetic"
SYN.mkdir(parents=True, exist_ok=True)

LOG = {
    "corridor": "Красноярск — Енисей — Туруханск — Нижняя Тунгуска — Тура",
    "assumption_note": "Поставки, флот и тарифы вымышлены для демонстрации (ТЗ допускает синтетические данные). Гидрология реальная.",
    "params": {
        "transit_to_tunguska_mouth_days": {"value": 7, "assumption": True},
        "transit_tunguska_to_tura_days": {"value": 5, "assumption": True},
        "prep_days_after_signal": {"value": 5, "assumption": True, "note": "сколько суток нужно, чтобы ускорить отправку"},
        "max_advance_days": {"value": 21, "assumption": True, "note": "отправку можно сдвинуть раньше не больше чем на 3 недели: груз должен быть закуплен и в порту"},
    },
    "tariffs_rub_per_t": {
        "river": {"value": 18000, "assumption": True},
        "early_dispatch_premium": {"value": 6000, "assumption": True, "note": "ускорение погрузки, хранение, перестановка флота"},
        "avia_emergency": {"value": 200000, "assumption": True, "note": "чартер Красноярск — Тура по срочной заявке"},
        "avia_contracted": {"value": 140000, "assumption": True, "note": "авиадоставка, законтрактованная заранее"},
        "winter_road": {"value": 35000, "assumption": True, "note": "зимник: уголь и стройматериалы"},
        "winter_road_unplanned_extra": {"value": 15000, "assumption": True, "note": "надбавка, если зимник не запланирован заранее"},
    },
    "shipments": [
        {"id": "TU-01", "cargo": "Продукты длительного хранения", "category": 1, "tonnes": 650, "planned_departure": "2026-06-24", "assumption": True},
        {"id": "TU-02", "cargo": "Топливо (ГСМ) для котельной", "category": 1, "tonnes": 1400, "planned_departure": "2026-07-02", "assumption": True},
        {"id": "TU-03", "cargo": "Продукты, овощи", "category": 1, "tonnes": 420, "planned_departure": "2026-07-14", "assumption": True},
        {"id": "TU-04", "cargo": "Лекарства и медизделия", "category": 1, "tonnes": 35, "planned_departure": "2026-07-18", "assumption": True},
        {"id": "TU-05", "cargo": "Продукты, крупы, мука", "category": 1, "tonnes": 560, "planned_departure": "2026-07-24", "assumption": True},
        {"id": "TU-06", "cargo": "Уголь", "category": 2, "tonnes": 900, "planned_departure": "2026-07-30", "assumption": True},
        {"id": "TU-07", "cargo": "Стройматериалы", "category": 3, "tonnes": 480, "planned_departure": "2026-08-06", "assumption": True},
        {"id": "TU-08", "cargo": "Продукты, бытовые товары", "category": 1, "tonnes": 380, "planned_departure": "2026-08-10", "assumption": True},
    ],
    "scenarios": {
        "base": {"label": "Базовый: диспетчер действует по сигналу «внимание»", "signal": "watch",
                 "extra_delay_days": 0, "fleet_flex_share": 0.6, "acceptance": 1.0},
        "cautious": {"label": "Осторожный: действует только по «тревоге», на неделю позже, флот и исполнение ограничены",
                     "signal": "alarm", "extra_delay_days": 7, "fleet_flex_share": 0.35, "acceptance": 0.7},
    },
}
P, T = LOG["params"], LOG["tariffs_rub_per_t"]
v = lambda x: x["value"]


def predict(row: pd.Series, h: int) -> float:
    m = MODEL["models"]["until_2025"][str(h)]
    x = (row[m["features"]].to_numpy(float) - np.array(m["mean"])) / np.array(m["scale"])
    return float(1 / (1 + np.exp(-(x @ np.array(m["coef"]) + m["intercept"]))))


feat = pd.read_csv(ROOT / "model/features_2016_2026.csv", parse_dates=["date"])
tura = feat[(feat.point == "tura") & (feat.date >= "2026-05-15") & (feat.date <= "2026-09-30")].copy()
qnav = float(tura.q_nav_m3s.iloc[0])
for h in (14, 30):
    tura["rec_margin"] = tura.margin - tura.recession_k_per_day * h
    tura[f"p{h}"] = tura.apply(lambda r: predict(r, h), axis=1)
thr14 = MODEL["models"]["until_2025"]["14"]["alarm_threshold"]
thr30 = MODEL["models"]["until_2025"]["30"]["alarm_threshold"]
tura["level"] = np.where(tura.p14 >= thr14, "тревога", np.where(tura.p30 >= thr30, "внимание", "норма"))
peak = tura[tura.date <= "2026-07-15"].sort_values("q_m3s").date.iloc[-1]
post = tura[tura.date > peak]
closure = post[post.q_m3s < qnav].date.iloc[0]
# Наблюдение за закрытием начинается с первого дня открытой навигации с нормальным сигналом.
open_day = tura[(tura.q_m3s >= qnav) & (tura.level == "норма")].date.iloc[0]
monitoring = tura[tura.date > open_day]
watch_day = monitoring[monitoring.p30 >= thr30].date.iloc[0]
alarm_day = monitoring[monitoring.p14 >= thr14].date.iloc[0]
q = tura.set_index("date").q_m3s


def passes(dep: pd.Timestamp) -> bool:
    start = dep + pd.Timedelta(days=v(P["transit_to_tunguska_mouth_days"]))
    end = start + pd.Timedelta(days=v(P["transit_tunguska_to_tura_days"]))
    return end <= q.index.max() and bool((q.loc[start:end] >= qnav).all())


def as_is():
    rows, total = [], 0.0
    for s in LOG["shipments"]:
        t = s["tonnes"]
        if passes(pd.Timestamp(s["planned_departure"])):
            mode, cost = "река (по плану)", t * v(T["river"])
        elif s["category"] == 1:
            mode, cost = "экстренная авиация", t * v(T["avia_emergency"])
        else:
            mode, cost = "зимник, не запланирован", t * (v(T["winter_road"]) + v(T["winter_road_unplanned_extra"]))
        rows.append({**s, "mode": mode, "cost_rub": round(cost)}); total += cost
    return rows, total


def with_module(sc: dict):
    signal = (watch_day if sc["signal"] == "watch" else alarm_day) + pd.Timedelta(days=sc["extra_delay_days"])
    ready = signal + pd.Timedelta(days=v(P["prep_days_after_signal"]))
    horizon = 30 if sc["signal"] == "watch" else 14
    close_by = (watch_day if sc["signal"] == "watch" else alarm_day) + pd.Timedelta(days=horizon)
    transit = pd.Timedelta(days=v(P["transit_to_tunguska_mouth_days"]) + v(P["transit_tunguska_to_tura_days"]))
    pending = {s["id"] for s in LOG["shipments"] if pd.Timestamp(s["planned_departure"]) >= signal
               and pd.Timestamp(s["planned_departure"]) + transit >= close_by}
    flex = sc["fleet_flex_share"] * sum(s["tonnes"] for s in LOG["shipments"] if s["id"] in pending)
    rows, total = [], 0.0
    for s in sorted(LOG["shipments"], key=lambda s: (s["category"], s["planned_departure"])):
        dep, t = pd.Timestamp(s["planned_departure"]), s["tonnes"]
        earliest = max(ready, dep - pd.Timedelta(days=v(P["max_advance_days"])))
        take = min(t, flex) if s["id"] in pending and earliest < dep and earliest + transit < close_by else 0
        flex -= take
        moved = take * sc["acceptance"]
        reserve = (t - moved) * sc["acceptance"] if s["id"] in pending else 0
        regular = t - moved - reserve
        # Фактический расход определяет результат отправки и расходы после принятия решения.
        river = (moved if moved and passes(earliest) else 0) + (regular if regular and passes(dep) else 0)
        failed = t - reserve - river
        priority = s["category"] == 1
        planned_rate = v(T["avia_contracted"] if priority else T["winter_road"])
        emergency_rate = v(T["avia_emergency"]) if priority else v(T["winter_road"]) + v(T["winter_road_unplanned_extra"])
        cost = river * v(T["river"]) + moved * v(T["early_dispatch_premium"]) + reserve * planned_rate + failed * emergency_rate
        modes = []
        if river:
            modes.append("река")
        if reserve:
            modes.append("авиация по контракту" if priority else "зимник по плану")
        if failed:
            modes.append("экстренная авиация" if priority else "внеплановый зимник")
        rows.append({**s, "mode": " + ".join(modes), "moved_t": round(moved), "reserved_t": round(reserve),
                     "by_river_t": round(river), "emergency_t": round(failed),
                     "new_departure": str(earliest.date()) if moved else None, "cost_rub": round(cost)})
        total += cost
    return signal, rows, total


def main() -> None:
    json.dump(LOG, open(SYN / "tura_2026_logistics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    base_rows, base_total = as_is()
    print(f"Q_nav Туры {qnav:.0f} м³/с; пик половодья {peak.date()}; окно закрылось по факту {closure.date()}")
    print(f"Сигнал «внимание» {watch_day.date()} (за {(closure - watch_day).days} сут), «тревога» {alarm_day.date()} (за {(closure - alarm_day).days} сут)")
    print(f"\nКак было: {base_total/1e6:.1f} млн ₽")
    for r in base_rows:
        print(f"  {r['id']} {r['cargo']:<30} {r['tonnes']:>5} т  {r['mode']:<24} {r['cost_rub']/1e6:6.1f}")
    result = {"model_version": MODEL["version"] + "/until_2025", "q_nav_m3s": qnav, "peak": str(peak.date()),
              "closure_fact": str(closure.date()), "watch_day": str(watch_day.date()), "alarm_day": str(alarm_day.date()),
              "thresholds": {"p30_watch": thr30, "p14_alarm": thr14},
              "as_is": {"total_rub": round(base_total), "rows": base_rows}, "scenarios": {}}
    for name, sc in LOG["scenarios"].items():
        sig, rows, total = with_module(sc)
        saved = base_total - total
        print(f"\n{sc['label']}: действие {sig.date()}, затраты {total/1e6:.1f} млн ₽, экономия {saved/1e6:.1f} млн ₽ ({saved/base_total:.0%})")
        for r in rows:
            print(f"  {r['id']} {r['tonnes']:>5} т  {r['mode']:<42} перенесено {r['moved_t']:>4} т  выход {r['new_departure']}  {r['cost_rub']/1e6:.1f}")
        result["scenarios"][name] = {"label": sc["label"], "action_day": str(sig.date()), "lead_days_to_closure": (closure - sig).days,
                                     "total_rub": round(total), "saved_rub": round(saved), "saved_share": round(saved / base_total, 3), "rows": rows}
    sens = []
    for avia in (120000, 200000, 280000):
        T["avia_emergency"]["value"], T["avia_contracted"]["value"] = avia, round(avia * 0.7)
        b = as_is()[1]
        sens.append({"avia_emergency": avia, "as_is_rub": round(b),
                     **{f"saved_{n}": round(b - with_module(sc)[2]) for n, sc in LOG["scenarios"].items()}})
    T["avia_emergency"]["value"], T["avia_contracted"]["value"] = 200000, 140000
    result["sensitivity"] = sens
    print("\nЧувствительность:", json.dumps(sens, ensure_ascii=False))
    tura[["date", "q_m3s", "q_nav_m3s", "p14", "p30", "level"]].to_csv(SYN / "tura_2026_timeline.csv", index=False, float_format="%.4g")
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    (SYN / "tura_2026_replay_result.json").write_text(payload, encoding="utf-8")
    (ROOT.parents[1] / "backend/app/risk/data/tura_2026_replay_result.json").write_text(payload, encoding="utf-8")


if __name__ == "__main__":
    main()
