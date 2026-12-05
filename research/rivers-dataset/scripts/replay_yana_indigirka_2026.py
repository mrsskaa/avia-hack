"""Ретроспектива «Яна и Индигирка, навигация 2026»: как было и как с модулем (агрегатор + финансы).

РЕАЛЬНОЕ (источники в REAL_FACTS):
  * гидрология и погода — GloFAS v4 + ERA5 на постах Джангкы (Усть-Куйга, Яна) и Воронцово (Индигирка);
  * модели — та же модель воды until_2025 (2026 год не видела) и модель льда (обучена на 2001–2024),
    объединённые агрегатором окна ровно так, как в бэкенде (app/window/service.py);
  * итог сезона: Яна — план >148 тыс. т, доставлено 107 тыс. т; Индигирка — >51 тыс. т, доставлено 36 тыс. т;
    недовезённое уходит на зимники, нужно >1,4 млрд ₽ дополнительно; причины — маловодье, поздняя
    отправка грузов, долги ГУП «ЖКХ РС(Я)» (2,225 млрд ₽ перед ЛОРП), шуга на Яне.
СИНТЕТИЧЕСКОЕ (assumption=true, ТЗ допускает): разбивка на партии, даты отгрузки, сроки в пути, тарифы.
Партии подобраны так, чтобы сценарий «как было» повторял реальный итог (41 тыс. т на Яне и 15 тыс. т на
Индигирке не дошли); надбавка за внеплановый зимник выведена из реальных 1,4 млрд ₽ на 56 тыс. т.

Факт закрытия окна — тот же, что у модели: расход у поста ниже порога проходимости Q_nav (5-й процентиль
июль–сентябрь 1997–2015, задан заранее).
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path.insert(0, str(REPO / "backend"))
from app.risk import service as water  # noqa: E402
from app.window import service as window  # noqa: E402

SYN = ROOT / "data/synthetic"
OUT_BACKEND = REPO / "backend/app/window/data"
VERSION = "until_2025"
D = date.fromisoformat

REAL_FACTS = [
    {"fact": "Яна: план завоза более 148 тыс. т, доставлено 107 тыс. т; проблемы — лёд, нагонные ветры, частые штормы",
     "source": "Министр МЧС РС(Я) Д. Лепчиков, круглый стол Ил Тумэн, RuNews24, 19.10.2026",
     "url": "https://runews24.ru/yakutsk/19/10/2026/v-yakutii-podveli-itogi-severnogo-zavoza-osnovnyie-problemyi-svyazanyi-s-finansirovaniem-i-melkovodem"},
    {"fact": "Индигирка: план более 51 тыс. т, доставлено 36 тыс. т; суда «Сибирский» и «Ленанефть» не прошли перекаты даже порожними",
     "source": "там же", "url": "https://runews24.ru/yakutsk/19/10/2026/v-yakutii-podveli-itogi-severnogo-zavoza-osnovnyie-problemyi-svyazanyi-s-finansirovaniem-i-melkovodem"},
    {"fact": "Недовезённое доставят зимниками: более 210 единиц техники и более 1,4 млрд ₽ дополнительного финансирования; ГУП «ЖКХ РС(Я)» должно ЛОРП 2,225 млрд ₽",
     "source": "Yakutia.Info, 20.10.2026", "url": "https://yakutia.info/news/v-il-tumene-obsudili-sryv-severnogo-zavoza-216218"},
    {"fact": "Причины — критическое маловодье, запоздалая отправка грузов и логистика; на Яне — позднее прибытие грузов в Нижнеянск, обмеление и шуга",
     "source": "InfraNews, 14.10.2026", "url": "https://www.infranews.ru/novosti/71703-severnyj-zavoz-v-arkticheskie-rajony-yakutii-zavershilsya-s-nedopostavkami/"},
]

LOG = {
    "corridor": "Якутск — Лена — море Лаптевых — Яна (Нижнеянск, Усть-Куйга) и Индигирка (Чокурдах)",
    "assumption_note": "Партии, даты, сроки в пути и тарифы — синтетика демо (ТЗ допускает). Гидрология, модели и итог сезона — реальные.",
    "rivers": {
        "yana": {"post": "dzhangky", "name": "Яна", "transit_to_check_days": [10, 14],
                 "plan_t": 148000, "delivered_t": 107000, "catalog_navigation_end": "2026-09-25"},
        "indigirka": {"post": "vorontsovo", "name": "Индигирка", "transit_to_check_days": [14, 17],
                      "plan_t": 51000, "delivered_t": 36000, "catalog_navigation_end": "2026-09-25"},
    },
    "params": {
        "prep_days_after_signal": {"value": 5, "assumption": True, "note": "сколько суток нужно, чтобы отправить готовый груз"},
        "funding_lead_days": {"value": 10, "assumption": True, "note": "сколько суток после решения нужно, чтобы оплатить партию и отгрузить её"},
        "payment_to_loading_days": {"value": 3, "assumption": True, "note": "как в финансовом правиле бэкенда"},
    },
    "tariffs_rub_per_t": {
        "river": {"value": 20000, "assumption": True, "note": "Якутск — Яна / Индигирка, река + море"},
        "winter_road_extra_unplanned": {"value": 25000, "assumption": False,
                                        "note": "реальные >1,4 млрд ₽ дополнительно на ~56 тыс. т недовезённого → ≈25 тыс. ₽/т сверх речного тарифа"},
        "winter_road_extra_planned": {"value": 17500, "assumption": True,
                                      "note": "зимник, законтрактованный заранее: без хранения, перевалки и срочности (−30%, как в кейсе Туры)"},
        "early_funding_cost": {"value": 1500, "assumption": True, "note": "цена денег: оплатить партию раньше (бридж-кредит, перенос платежей)"},
        "avia_emergency": {"value": 200000, "assumption": True, "note": "срочная авиадоставка продуктов"},
        "avia_contracted": {"value": 140000, "assumption": True, "note": "авиадоставка, законтрактованная заранее"},
    },
    # planned — дата отгрузки по контракту; ready — когда груз фактически готов из-за долгов (ЖКХ → перевозчик, разрез).
    "shipments": [
        {"id": "YA-01", "river": "yana", "cargo": "ГСМ для котельных", "category": 1, "tonnes": 14000,
         "planned": "2026-07-20", "ready": "2026-07-25", "finance": "оплачено", "assumption": True},
        {"id": "YA-02", "river": "yana", "cargo": "Уголь (Джебарики-Хая)", "category": 1, "tonnes": 16000,
         "planned": "2026-08-01", "ready": "2026-09-14", "finance": "долг перед перевозчиком, перебои с отгрузкой на разрезе", "assumption": True},
        {"id": "YA-03", "river": "yana", "cargo": "Дизтопливо для ДЭС", "category": 1, "tonnes": 15000,
         "planned": "2026-08-10", "ready": "2026-09-12", "finance": "предоплата перевозчику просрочена", "assumption": True},
        {"id": "YA-04", "river": "yana", "cargo": "Уголь, резерв котельных", "category": 2, "tonnes": 9800,
         "planned": "2026-08-20", "ready": "2026-09-18", "finance": "предоплата просрочена", "assumption": True},
        {"id": "YA-05", "river": "yana", "cargo": "Продукты", "category": 1, "tonnes": 200,
         "planned": "2026-08-25", "ready": "2026-09-15", "finance": "оплата задержана", "assumption": True},
        {"id": "IN-01", "river": "indigirka", "cargo": "ГСМ для котельных", "category": 1, "tonnes": 8000,
         "planned": "2026-07-25", "ready": "2026-07-28", "finance": "оплачено", "assumption": True},
        {"id": "IN-02", "river": "indigirka", "cargo": "Уголь", "category": 1, "tonnes": 9000,
         "planned": "2026-08-05", "ready": "2026-09-10", "finance": "долг перед перевозчиком", "assumption": True},
        {"id": "IN-03", "river": "indigirka", "cargo": "Нефтепродукты", "category": 1, "tonnes": 6000,
         "planned": "2026-08-15", "ready": "2026-09-08", "finance": "предоплата просрочена", "assumption": True},
    ],
    "finance_known_on": {"value": "2026-07-15", "assumption": True,
                         "note": "дата, когда просрочки по оплате видны в ЕИС / у перевозчика и попадают в модуль"},
    "scenarios": {
        "base": {"label": "Базовый: деньги — первым партиям под риском, по сигналу «внимание» — зимник заранее",
                 "signal": "watch", "extra_delay_days": 0, "funding_share": 0.4, "acceptance": 1.0},
        "cautious": {"label": "Осторожный: денег хватает на 20% партий, действуют по «тревоге» на неделю позже, исполняют 70%",
                     "signal": "alarm", "extra_delay_days": 7, "funding_share": 0.2, "acceptance": 0.7},
    },
}
P, T = LOG["params"], LOG["tariffs_rub_per_t"]
v = lambda x: x["value"]  # noqa: E731


def season(post: str, use_ice: bool) -> list[dict]:
    out, day = [], D("2026-05-15")
    while day <= D("2026-10-31"):
        try:
            f = window.forecast(post, day, VERSION, use_ice=use_ice)
            w = f["water"]
            h14, h30 = f["horizons"]
            out.append({"date": day, "q": w["q_m3s"], "q_nav": w["q_nav_m3s"], "level": f["level"], "cause": f["cause"],
                        "water_level": w["level"], "p14": h14["probability"], "p30": h30["probability"],
                        "p14_water": h14["p_water"], "p14_ice": h14["p_ice"], "p30_water": h30["p_water"], "p30_ice": h30["p_ice"]})
        except window.WindowDataError:
            pass
        day += timedelta(days=1)
    return out


def key_dates(rows: list[dict], level_key: str) -> dict:
    peak = max((r for r in rows if r["date"] <= D("2026-07-15")), key=lambda r: r["q"])
    post = [r for r in rows if r["date"] > peak["date"]]
    closure = next(r["date"] for r in post if r["q"] < r["q_nav"])
    watch = next(r["date"] for r in post if r[level_key] != "normal")
    alarm = next(r["date"] for r in post if r[level_key] == "alarm")
    ice_join = next((r["date"] for r in post if r.get("cause") in ("ice", "water_and_ice")), None)
    return {"peak": peak["date"], "closure": closure, "watch": watch, "alarm": alarm, "ice_joins": ice_join}


RIVER_Q: dict[str, dict[date, tuple[float, float]]] = {}


def passes(river: str, dep: date) -> bool:
    a, b = LOG["rivers"][river]["transit_to_check_days"]
    q = RIVER_Q[river]
    days = [dep + timedelta(days=k) for k in range(a, b + 1)]
    return all(d in q and q[d][0] >= q[d][1] for d in days)


def as_is() -> tuple[list[dict], float]:
    rows, total = [], 0.0
    for s in LOG["shipments"]:
        t, ready = s["tonnes"], D(s["ready"])
        if passes(s["river"], ready):
            mode, cost = "река", t * v(T["river"])
        elif s["cargo"] == "Продукты":
            mode, cost = "срочная авиация", t * v(T["avia_emergency"])
        else:
            mode, cost = "зимник, внепланово (+хранение, перевалка)", t * (v(T["river"]) + v(T["winter_road_extra_unplanned"]))
        rows.append(s | {"departure": s["ready"], "mode": mode, "cost_rub": round(cost)})
        total += cost
    return rows, total


def with_module(sc: dict, dates: dict, use_finance: bool = True) -> tuple[list[dict], float, dict]:
    """Финансовый блок (15.07) направляет деньги первым партиям под риском; сигнал окна решает судьбу остальных."""
    fin_day = D(v(LOG["finance_known_on"]))
    at_risk = [s for s in LOG["shipments"] if not passes(s["river"], D(s["ready"]))]
    budget = sc["funding_share"] * sum(s["tonnes"] for s in at_risk) if use_finance else 0.0
    rows, total, actions = [], 0.0, {}
    for s in sorted(LOG["shipments"], key=lambda s: (s["category"], s["planned"])):
        t, ready, planned = s["tonnes"], D(s["ready"]), D(s["planned"])
        if passes(s["river"], ready):
            rows.append(s | {"departure": s["ready"], "mode": "река", "funded_t": 0, "cost_rub": round(t * v(T["river"]))})
            total += t * v(T["river"])
            continue
        sig = dates[s["river"]]["watch" if sc["signal"] == "watch" else "alarm"] + timedelta(days=sc["extra_delay_days"])
        actions[s["river"]] = sig
        # 1) финансы: оплатить партию раньше → готова к max(план, решение + срок на оплату)
        new_ready = max(planned, fin_day + timedelta(days=v(P["funding_lead_days"])))
        alloc = min(t, budget) if passes(s["river"], new_ready) else 0.0
        budget -= alloc
        funded = alloc * sc["acceptance"]
        rest = t - funded
        cost = funded * (v(T["river"]) + v(T["early_funding_cost"]))
        # 2) окно: по сигналу агрегатора остаток не отправляют в ловушку, а заранее контрактуют зимник / авиацию.
        #    Если сигнал пришёл после отгрузки — судно уже ушло, исход как в реальности.
        acc = sc["acceptance"]
        if sig > ready:
            late = "срочная авиация" if s["cargo"] == "Продукты" else "зимник, внепланово (сигнал после отгрузки)"
            cost += rest * (v(T["avia_emergency"]) if s["cargo"] == "Продукты" else v(T["river"]) + v(T["winter_road_extra_unplanned"]))
            mode = f"река после ранней оплаты ({round(funded)} т) + {late}" if funded else late
            rows.append(s | {"departure": str(new_ready) if funded else None, "mode": mode, "funded_t": round(funded),
                             "decision_day": str(sig), "cost_rub": round(cost)})
            total += cost
            continue
        if s["cargo"] == "Продукты":
            cost += rest * (acc * v(T["avia_contracted"]) + (1 - acc) * v(T["avia_emergency"]))
            mode = "авиация по контракту"
        else:
            cost += rest * (v(T["river"]) + acc * v(T["winter_road_extra_planned"]) + (1 - acc) * v(T["winter_road_extra_unplanned"]))
            mode = "зимник по плану"
        if funded:
            mode = f"река после ранней оплаты ({round(funded)} т) + {mode}" if rest > 0.5 else "река после ранней оплаты"
        rows.append(s | {"departure": str(new_ready) if funded else None, "mode": mode, "funded_t": round(funded),
                         "decision_day": str(sig), "cost_rub": round(cost)})
        total += cost
    return rows, total, {k: str(x) for k, x in actions.items()}


def main() -> None:
    SYN.mkdir(parents=True, exist_ok=True)
    result = {"model": {"water": water.model()["version"] + "/" + VERSION, "aggregator": window.config()["version"],
                        "thresholds": window.config()["thresholds"]},
              "real_facts": REAL_FACTS, "logistics_note": LOG["assumption_note"], "rivers": {}}
    dates, timeline = {}, []
    for river, meta in LOG["rivers"].items():
        agg, wat = season(meta["post"], True), season(meta["post"], False)
        RIVER_Q[river] = {r["date"]: (r["q"], r["q_nav"]) for r in agg}
        da, dw = key_dates(agg, "level"), key_dates(wat, "level")
        dates[river] = da
        result["rivers"][river] = {
            "name": meta["name"], "post": meta["post"], "q_nav_m3s": agg[0]["q_nav"],
            "plan_t": meta["plan_t"], "delivered_t": meta["delivered_t"], "undelivered_t": meta["plan_t"] - meta["delivered_t"],
            "peak": str(da["peak"]), "closure_fact": str(da["closure"]),
            "aggregator": {"watch": str(da["watch"]), "alarm": str(da["alarm"]), "ice_joins": str(da["ice_joins"]),
                           "lead_watch_days": (da["closure"] - da["watch"]).days, "lead_alarm_days": (da["closure"] - da["alarm"]).days},
            "water_only": {"watch": str(dw["watch"]), "alarm": str(dw["alarm"]),
                           "lead_watch_days": (dw["closure"] - dw["watch"]).days, "lead_alarm_days": (dw["closure"] - dw["alarm"]).days},
            "finance_flag": v(LOG["finance_known_on"]),
            "lead_finance_days": (da["closure"] - D(v(LOG["finance_known_on"]))).days,
        }
        timeline += [{"river": river, **{k: (str(x) if isinstance(x, date) else x) for k, x in r.items()}} for r in agg]
        print(f"{meta['name']} ({meta['post']}): окно закрылось {da['closure']}; агрегатор «внимание» {da['watch']}, «тревога» "
              f"{da['alarm']}, лёд с {da['ice_joins']}; только вода «внимание» {dw['watch']}, «тревога» {dw['alarm']}")

    base_rows, base_total = as_is()
    fail_t = sum(r["tonnes"] for r in base_rows if r["mode"] != "река")
    print(f"\nКак было: {base_total/1e6:,.0f} млн ₽; не дошло рекой {fail_t:,} т")
    result["as_is"] = {"total_rub": round(base_total), "undelivered_by_river_t": fail_t,
                       "extra_vs_river_rub": round(base_total - sum(r["tonnes"] for r in base_rows) * v(T["river"])),
                       "rows": base_rows}
    print(f"  надбавка к речной доставке {result['as_is']['extra_vs_river_rub']/1e9:.2f} млрд ₽ (реально >1,4 млрд ₽)")
    result["scenarios"] = {}
    for name, sc in LOG["scenarios"].items():
        rows, total, act = with_module(sc, dates)
        saved = base_total - total
        river_t = sum(r["funded_t"] for r in rows) + sum(r["tonnes"] for r in rows if r["mode"] == "река")
        plan_t = sum(r["tonnes"] for r in rows)
        result["scenarios"][name] = {"label": sc["label"], "decision_days": act, "finance_day": v(LOG["finance_known_on"]),
                                     "total_rub": round(total), "saved_rub": round(saved), "saved_share": round(saved / base_total, 3),
                                     "by_river_t": round(river_t), "by_river_share": round(river_t / plan_t, 3),
                                     "rows": rows}
        print(f"\n{sc['label']}: {total/1e6:,.0f} млн ₽, экономия {saved/1e6:,.0f} млн ₽ ({saved/base_total:.0%}); рекой {river_t:,.0f} т")
        for r in rows:
            print(f"  {r['id']} {r['tonnes']:>6} т  {r['mode']:<55} {r['cost_rub']/1e6:7.1f}")
    # Вклад блоков: что даёт одна модель воды (без финансов и льда) против полного модуля.
    rows_w, total_w, _ = with_module(LOG["scenarios"]["base"], {r: {"watch": D(result["rivers"][r]["water_only"]["watch"]),
                                                                    "alarm": D(result["rivers"][r]["water_only"]["alarm"])}
                                                                for r in LOG["rivers"]}, use_finance=False)
    result["comparison"] = {
        "reaction_by_fact": {"label": "Реакция по факту (как было)", "total_rub": round(base_total), "saved_rub": 0},
        "water_only": {"label": "Только модель воды: зимник заранее, финансы не видны", "total_rub": round(total_w),
                       "saved_rub": round(base_total - total_w)},
        "module_base": {"label": "Модуль: финансы + агрегатор воды и льда", "total_rub": result["scenarios"]["base"]["total_rub"],
                        "saved_rub": result["scenarios"]["base"]["saved_rub"]},
    }
    print("\nСравнение:", json.dumps({k: round(x["saved_rub"] / 1e6) for k, x in result["comparison"].items()}, ensure_ascii=False))
    sens = []
    for extra in (15000, 25000, 35000):
        T["winter_road_extra_unplanned"]["value"], T["winter_road_extra_planned"]["value"] = extra, round(extra * 0.7)
        b = as_is()[1]
        sens.append({"winter_road_extra_unplanned": extra, "as_is_rub": round(b),
                     **{f"saved_{n}": round(b - with_module(sc, dates)[1]) for n, sc in LOG["scenarios"].items()}})
    T["winter_road_extra_unplanned"]["value"], T["winter_road_extra_planned"]["value"] = 25000, 17500
    result["sensitivity"] = sens
    print("Чувствительность:", json.dumps(sens, ensure_ascii=False))

    json.dump(LOG, open(SYN / "yana_indigirka_2026_logistics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    with open(SYN / "yana_indigirka_2026_timeline.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(timeline[0]))
        w.writeheader()
        w.writerows(timeline)
    payload = json.dumps(result, ensure_ascii=False, indent=2, default=str)
    (SYN / "yana_indigirka_2026_replay_result.json").write_text(payload, encoding="utf-8")
    (OUT_BACKEND / "yana_indigirka_2026_replay.json").write_text(payload, encoding="utf-8")
    (OUT_BACKEND / "yana_indigirka_2026_logistics.json").write_text(json.dumps(LOG, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
