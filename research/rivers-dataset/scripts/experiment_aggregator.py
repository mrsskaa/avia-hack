"""ЭКСПЕРИМЕНТ: совместная работа модели воды (основное решение) и модели льда через агрегатор.

Модель воды пересчитывается как в ml_pipeline.py, обучение ТОЛЬКО на 6 исходных постах (без изменений).
Модель льда — как в ice_pipeline.py. Обе — расширяющееся окно по годам 2010–2024
(год проверки модель не видит). Даты решения 15.08–31.10, только до ледостава (после него вода не важна).

Посты: где есть и даты льда MODIS, и модель воды:
  основные (вода обучена на них): tabaga, kolymskoye, tura;
  дополнительно (для воды — перенос): kusur, srednekolymsk, okhotsky_perevoz, verkhoyansky_perevoz.
Вилюй исключён (завышенный GloFAS из-за водохранилища).

Агрегатор (без обучения):
  уровень = худший из двух; причина сохраняется;
  p_окно = 1 − (1 − p_вода)(1 − p_лёд)  (если риски независимы — проверяем).
Общее событие: «окно закроется в ближайшие h суток» = маловодье ИЛИ ледостав.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
import ice_pipeline as I  # noqa: E402
import ml_pipeline as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "model"
ORIG = ["dzhangky", "ubileinaya", "vorontsovo", "kolymskoye", "tabaga", "tura"]
MAIN = ["tabaga", "kolymskoye", "tura"]
EXTRA = ["kusur", "srednekolymsk", "okhotsky_perevoz", "verkhoyansky_perevoz"]
TEST_YEARS = range(2010, 2025)
THR_W = {14: 0.23, 30: 0.17}     # пороги основного решения (воды)
ice_model = json.loads((OUT / "ice_model.json").read_text(encoding="utf-8"))
THR_I = {int(h): v["alarm_threshold"] for h, v in ice_model["models"].items()}


def water_predictions(h: int) -> pd.DataFrame:
    base = M.load()
    d = M.add_target(base.copy(), h).dropna(subset=["y"] + M.FEATURES)
    parts = []
    for ty in TEST_YEARS:
        tr = M.train_slice(d[d.point.isin(ORIG)], ty, h)            # как в основном решении
        m = d.date.dt.month
        te = d[(d.year == ty) & d.point.isin(MAIN + EXTRA) & m.isin([8, 9, 10])].copy()
        te = te[~((te.date.dt.month == 8) & (te.date.dt.day < 15))]
        te["p_w"] = M.fit(tr).predict_proba(te[M.FEATURES])[:, 1]
        parts.append(te[["point", "date", "y", "p_w"]].rename(columns={"y": "y_w"}))
    return pd.concat(parts)


def ice_predictions(h: int) -> pd.DataFrame:
    f = I.add_days_to_clim_zero(pd.read_csv(ROOT / "data/ice/ice_features.csv", parse_dates=["date"]))
    lab = pd.read_csv(ROOT / "data/ice/modis_ice_dates.csv", parse_dates=["freezeup_date", "breakup_date"])
    d = I.labeled(f, lab)
    d["y"] = (d.days_left <= h).astype(float)
    parts = []
    for ty in TEST_YEARS:
        tr, te = d[d.hy < ty], d[(d.hy == ty) & d.point.isin(MAIN + EXTRA)].copy()
        te["p_i"] = I.fit(tr).predict_proba(te[I.FEATURES])[:, 1]
        parts.append(te[["point", "date", "hy", "days_left", "y", "p_i"]].rename(columns={"y": "y_i"}))
    return pd.concat(parts)


def level(p14: np.ndarray, p30: np.ndarray, t14: float, t30: float) -> np.ndarray:
    return np.where(p14 >= t14, 2, np.where(p30 >= t30, 1, 0))      # 0 норма, 1 внимание, 2 тревога


def score(y, p, thr, prob=True):
    sc = M.scores(y, p, thr, prob=prob)
    return {"ROC_AUC": round(roc_auc_score(y, p), 3) if prob and len(np.unique(p)) > 2 else None,
            "CSI": round(sc["CSI"], 3), "POD": round(sc["POD"], 3), "FAR": round(sc["FAR"], 3), "REV_max": round(sc["REV_max"], 3)}


def main() -> None:
    rows, corr_rows, overlap_rows, cause_rows, season_rows = [], [], [], [], []
    J = {}
    for h in (14, 30):
        W, Ic = water_predictions(h), ice_predictions(h)
        D = W.merge(Ic, on=["point", "date"], how="inner")
        D["y_any"] = ((D.y_w + D.y_i) > 0).astype(float)
        D["p_comb"] = 1 - (1 - D.p_w) * (1 - D.p_i)
        D["p_max"] = np.maximum(D.p_w, D.p_i)
        D["a_w"], D["a_i"] = (D.p_w >= THR_W[h]).astype(int), (D.p_i >= THR_I[h]).astype(int)
        D["a_or"] = ((D.a_w + D.a_i) > 0).astype(int)
        J[h] = D
        D.to_csv(OUT / f"aggregator_predictions_h{h}.csv", index=False, float_format="%.4g")
        # честный порог: для года Y подбирается только на годах до Y (по прогнозам «вслепую»)
        D["year"] = D.date.dt.year
        nested = []
        for ty in range(2012, 2025):
            past, cur = D[D.year < ty], D[D.year == ty].copy()
            if cur.empty or past.y_any.nunique() < 2:
                continue
            thr = M.best_threshold(past.y_any.to_numpy(), past.p_comb.to_numpy())
            cur["a_nested"] = (cur.p_comb >= thr).astype(float)
            cur["thr"] = thr
            nested.append(cur)
        Nn = pd.concat(nested)
        for grp, sub in (("основные посты", Nn[Nn.point.isin(MAIN)]), ("все 7 постов", Nn)):
            y = sub.y_any.to_numpy()
            sc_n = M.scores(y, sub.a_nested.to_numpy(), 0.5, prob=False)
            sc_w = M.scores(y, sub.p_w.to_numpy(), THR_W[h])
            rows.append({"h": h, "посты": grp, "сигнал": "агрегатор p_окно, честный порог по прошлым годам (2012–2024)",
                         "доля_событий": round(y.mean(), 3), "ROC_AUC": None, "CSI": round(sc_n["CSI"], 3),
                         "POD": round(sc_n["POD"], 3), "FAR": round(sc_n["FAR"], 3), "REV_max": round(sc_n["REV_max"], 3),
                         "порог_медиана": round(float(sub.thr.median()), 2)})
            rows.append({"h": h, "посты": grp, "сигнал": "только вода, те же годы 2012–2024",
                         "доля_событий": round(y.mean(), 3), "ROC_AUC": None, "CSI": round(sc_w["CSI"], 3),
                         "POD": round(sc_w["POD"], 3), "FAR": round(sc_w["FAR"], 3), "REV_max": round(sc_w["REV_max"], 3)})
        for grp, sub in (("основные посты", D[D.point.isin(MAIN)]), ("все 7 постов", D)):
            y = sub.y_any.to_numpy()
            clim = sub.groupby([sub.point, sub.date.dt.dayofyear]).y_any.transform("mean").to_numpy()  # грубая норма
            bs_c = np.mean((clim - y) ** 2)
            for name, p, thr, prob in (("только вода", sub.p_w.to_numpy(), THR_W[h], True),
                                       ("только лёд", sub.p_i.to_numpy(), THR_I[h], True),
                                       ("агрегатор: тревога любой из двух", sub.a_or.to_numpy().astype(float), 0.5, False),
                                       ("агрегатор: p_окно = 1−(1−p_w)(1−p_i)", sub.p_comb.to_numpy(), M.best_threshold(y, sub.p_comb.to_numpy()), True),
                                       ("агрегатор: p = max(p_w, p_i)", sub.p_max.to_numpy(), M.best_threshold(y, sub.p_max.to_numpy()), True)):
                r = {"h": h, "посты": grp, "сигнал": name, "доля_событий": round(y.mean(), 3), **score(y, p, thr, prob)}
                if prob:
                    r["BSS_к_норме"] = round(1 - np.mean((p - y) ** 2) / bs_c, 3)
                rows.append(r)
        # корреляция и независимость
        corr_rows.append({"h": h, "Pearson(p_w,p_i)": round(D[["p_w", "p_i"]].corr().iloc[0, 1], 3),
                          "Spearman(p_w,p_i)": round(D[["p_w", "p_i"]].corr("spearman").iloc[0, 1], 3),
                          "phi(события)": round(D[["y_w", "y_i"]].corr().iloc[0, 1], 3),
                          "P(вода)": round(D.y_w.mean(), 3), "P(лёд)": round(D.y_i.mean(), 3),
                          "P(оба) факт": round((D.y_w * D.y_i).mean(), 3),
                          "P(оба) если независимы": round(D.y_w.mean() * D.y_i.mean(), 3)})
        # пересечение тревог
        n = len(D)
        overlap_rows.append({"h": h, "тревога только вода": round(((D.a_w == 1) & (D.a_i == 0)).sum() / n, 3),
                             "тревога только лёд": round(((D.a_w == 0) & (D.a_i == 1)).sum() / n, 3),
                             "тревога обе": round(((D.a_w == 1) & (D.a_i == 1)).sum() / n, 3),
                             "тревог нет": round(((D.a_w == 0) & (D.a_i == 0)).sum() / n, 3),
                             "противоречие: вода тревога, событие только ледовое": int(((D.a_w == 1) & (D.y_w == 0) & (D.y_i == 1)).sum()),
                             "противоречие: лёд тревога, событие только водное": int(((D.a_i == 1) & (D.y_i == 0) & (D.y_w == 1)).sum())})
        # вклад причин в закрытие окна
        ev = D[D.y_any == 1]
        cause_rows.append({"h": h, "дней с событием": len(ev), "только маловодье": round(((ev.y_w == 1) & (ev.y_i == 0)).mean(), 3),
                           "только ледостав": round(((ev.y_w == 0) & (ev.y_i == 1)).mean(), 3),
                           "оба": round(((ev.y_w == 1) & (ev.y_i == 1)).mean(), 3),
                           "поймано агрегатором (любой из двух)": round(ev.a_or.mean(), 3),
                           "поймано только водой": round(ev.a_w.mean(), 3), "поймано только льдом": round(ev.a_i.mean(), 3)})
    # уровни по сезону и срок предупреждения общего события (по h=14 и h=30 вместе)
    S = J[14][["point", "date", "hy", "p_w", "p_i", "y_any", "y_w", "y_i"]].merge(
        J[30][["point", "date", "p_w", "p_i"]].rename(columns={"p_w": "p_w30", "p_i": "p_i30"}), on=["point", "date"])
    S["lvl_w"] = level(S.p_w.values, S.p_w30.values, THR_W[14], THR_W[30])
    S["lvl_i"] = level(S.p_i.values, S.p_i30.values, THR_I[14], THR_I[30])
    S["lvl"] = np.maximum(S.lvl_w, S.lvl_i)
    S["cause"] = np.where(S.lvl == 0, "—", np.where(S.lvl_w > S.lvl_i, "вода", np.where(S.lvl_i > S.lvl_w, "лёд", "вода и лёд")))
    for (pt, hy), g in S.groupby(["point", "hy"]):
        g = g.sort_values("date")
        first_ev = g[g.y_any == 1].date.min()     # первый день, после которого окно закроется в ≤14 сут
        first_sig = g[g.lvl >= 1].date.min()
        season_rows.append({"point": pt, "hy": hy, "первый_день_события_h14": first_ev, "первый_сигнал": first_sig,
                            "сигнал_раньше_события_сут": (first_ev - first_sig).days if pd.notna(first_ev) and pd.notna(first_sig) else None,
                            "причина_первого_сигнала": g[g.lvl >= 1].cause.iloc[0] if (g.lvl >= 1).any() else "—"})
    R, C, O, K, SS = map(pd.DataFrame, (rows, corr_rows, overlap_rows, cause_rows, season_rows))
    print("1. Качество на общем событии «окно закроется в ближайшие h суток»:\n", R.to_string(index=False))
    print("\n2. Корреляция и независимость рисков:\n", C.to_string(index=False))
    print("\n3. Пересечение тревог (доли дней) и противоречия (дни):\n", O.to_string(index=False))
    print("\n4. Почему закрывается окно и кто это ловит:\n", K.to_string(index=False))
    print("\n5. Причина первого сигнала по сезонам:\n", SS.причина_первого_сигнала.value_counts().to_string())
    print("   сигнал раньше события, медиана сут:", SS.сигнал_раньше_события_сут.median())
    for name, df in (("aggregator_metrics", R), ("aggregator_correlation", C), ("aggregator_overlap", O),
                     ("aggregator_causes", K), ("aggregator_seasons", SS)):
        df.to_csv(OUT / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
