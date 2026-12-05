"""Итоговая модель льда (ЭКСПЕРИМЕНТ, подключается за флагом; модель воды не меняется).

Событие: «в ближайшие h суток встанет лёд» (h = 14, 30). Даты решения — 15 августа … 31 октября,
только дни до ледостава. Цель — даты ледостава MODIS (Qiu et al., 2026) на 9 постах, 2001–2024.
Модель — логистическая регрессия, одна на все посты (как у модели воды).

Шаги:
 1. Проверка по годам (расширяющееся окно 2010–2024): метрики и порог тревоги по CSI.
 2. Перенос на пост, которого модель не видела (9 постов по очереди) — случай Яны и Индигирки.
 3. Итоговая модель на всех годах → model/ice_model.json (среднее, масштаб, коэффициенты).
 4. Таблица признаков для бэкенда на все 12 постов → model/ice_features_backend.csv.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
import ml_pipeline as M  # noqa: E402  (метрики тревог те же, что у модели воды)

ROOT = Path(__file__).resolve().parents[1]
ICE = ROOT / "data/ice"
OUT = ROOT / "model"
HORIZONS = (14, 30)
TEST_YEARS = range(2010, 2025)
C_REG = 0.3
FEATURES = ["water_temp_proxy_c", "t2m_ma7", "t2m_ma14", "t2m_ma30", "t2m_anom_14", "cooling_rate_14d",
            "frost_days_14", "afdd", "snowfall_7d", "wind_x_frost_7d", "diurnal_range_7d", "rel_velocity",
            "q_rel_autumn", "doy_sin", "doy_cos", "lat", "log_area", "days_to_clim_zero"]
LABELS_RU = {
    "water_temp_proxy_c": "расчётная температура воды", "t2m_ma7": "температура воздуха за 7 суток",
    "t2m_ma14": "температура воздуха за 14 суток", "t2m_ma30": "температура воздуха за 30 суток",
    "t2m_anom_14": "отклонение температуры от нормы за 14 суток", "cooling_rate_14d": "скорость остывания воды",
    "frost_days_14": "морозных дней за 14 суток", "afdd": "накопленный мороз после остывания воды",
    "snowfall_7d": "снегопад за 7 суток (снежура)", "wind_x_frost_7d": "выхолаживание ветром",
    "diurnal_range_7d": "суточный размах температуры (ясное небо)", "rel_velocity": "относительная скорость течения",
    "q_rel_autumn": "осенняя водность", "doy_sin": "сезон (синус дня года)", "doy_cos": "сезон (косинус дня года)",
    "lat": "широта", "log_area": "площадь водосбора", "days_to_clim_zero": "дней до перехода нормы температуры через 0 °C",
}


def add_days_to_clim_zero(f: pd.DataFrame) -> pd.DataFrame:
    """Сколько суток до дня, когда климатическая норма температуры уходит ниже нуля (по посту)."""
    out = []
    for pt, g in f.groupby("point"):
        clim = g.groupby(g.date.dt.dayofyear).t2m_clim.first()
        first_neg = {d: next((x - d for x in range(d, 367) if clim.get(x, 1) < 0), 60) for d in range(1, 367)}
        out.append(g.date.dt.dayofyear.map(first_neg))
    f["days_to_clim_zero"] = pd.concat(out).reindex(f.index)
    return f


def decision_days(f: pd.DataFrame) -> pd.Series:
    m, d = f.date.dt.month, f.date.dt.day
    return m.isin([8, 9, 10]) & ~((m == 8) & (d < 15))


def labeled(f: pd.DataFrame, lab: pd.DataFrame) -> pd.DataFrame:
    fz = lab.dropna(subset=["freezeup_date"]).set_index(["point", "hy"]).freezeup_date
    d = f[f.point.isin(lab.point.unique()) & decision_days(f)].copy()
    d["hy"] = np.where(d.date.dt.month >= 8, d.date.dt.year + 1, d.date.dt.year)
    d["fz"] = [fz.get((p, h), pd.NaT) for p, h in zip(d.point, d.hy)]
    d = d.dropna(subset=["fz"])
    d = d[d.date < d.fz]
    d["days_left"] = (d.fz - d.date).dt.days
    return d


def fit(tr: pd.DataFrame):
    return make_pipeline(StandardScaler(), LogisticRegression(C=C_REG, max_iter=3000)).fit(tr[FEATURES], tr.y)


def summarize(P: pd.DataFrame, thr: float, base: str) -> dict:
    y, p = P.y.to_numpy(), P.p.to_numpy()
    sc = M.scores(y, p, thr)
    return {"ROC_AUC": round(roc_auc_score(y, p), 3), "BSS": round(1 - np.mean((p - y) ** 2) / np.mean((P[base] - y) ** 2), 3),
            "CSI": round(sc["CSI"], 3), "POD": round(sc["POD"], 3), "FAR": round(sc["FAR"], 3), "REV_max": round(sc["REV_max"], 3)}


def lead_days(P: pd.DataFrame, thr: float) -> pd.Series:
    """За сколько суток до ледостава сигнал впервые перешёл порог (по каждому сезону и посту)."""
    first = P[P.p >= thr].groupby(["point", "hy"]).days_left.max()
    return first.reindex(P.groupby(["point", "hy"]).size().index)


def main() -> None:
    f = add_days_to_clim_zero(pd.read_csv(ICE / "ice_features.csv", parse_dates=["date"]))
    lab = pd.read_csv(ICE / "modis_ice_dates.csv", parse_dates=["freezeup_date", "breakup_date"])
    d = labeled(f, lab)
    rows, export = [], {"version": "ice-logit-1.0", "status": "experimental",
                        "event": "ледостав в ближайшие h суток (дата ледостава — MODIS, Qiu et al., 2026)",
                        "decision_window": "15 августа — 31 октября, только до ледостава",
                        "labels_points": sorted(lab.point.unique()), "feature_labels_ru": LABELS_RU, "models": {}}
    for h in HORIZONS:
        d["y"] = (d.days_left <= h).astype(float)
        # 1. по годам
        parts = []
        for ty in TEST_YEARS:
            tr, te = d[d.hy < ty], d[d.hy == ty].copy()
            te["p"] = fit(tr).predict_proba(te[FEATURES])[:, 1]
            cl = tr.groupby(["point", tr.date.dt.dayofyear]).y.mean()
            te["clim"] = [cl.get((p, x), tr.y.mean()) for p, x in zip(te.point, te.date.dt.dayofyear)]
            parts.append(te)
        V = pd.concat(parts)
        thr = M.best_threshold(V.y.to_numpy(), V.p.to_numpy())
        lv = lead_days(V, thr)
        rows.append({"h": h, "проверка": "по годам 2010–2024", "порог": thr, **summarize(V, thr, "clim"),
                     "срок_предупр_медиана_сут": float(lv.median()), "доля_сезонов_с_сигналом_за_7+_сут": round(float((lv >= 7).mean()), 2)})
        # 2. перенос на новый пост
        parts = []
        for p in d.point.unique():
            tr, te = d[d.point != p], d[d.point == p].copy()
            te["p"] = fit(tr).predict_proba(te[FEATURES])[:, 1]
            cl = tr.groupby(tr.date.dt.dayofyear).y.mean()
            te["clim"] = [cl.get(x, tr.y.mean()) for x in te.date.dt.dayofyear]
            parts.append(te)
        L = pd.concat(parts)
        ll = lead_days(L, thr)
        rows.append({"h": h, "проверка": "перенос на новый пост", "порог": thr, **summarize(L, thr, "clim"),
                     "срок_предупр_медиана_сут": float(ll.median()), "доля_сезонов_с_сигналом_за_7+_сут": round(float((ll >= 7).mean()), 2)})
        # 3. итоговая модель
        m = fit(d)
        sc, lr = m[0], m[-1]
        export["models"][str(h)] = {"features": FEATURES, "mean": sc.mean_.round(6).tolist(), "scale": sc.scale_.round(6).tolist(),
                                    "coef": lr.coef_[0].round(6).tolist(), "intercept": round(float(lr.intercept_[0]), 6),
                                    "alarm_threshold": thr, "trained_rows": int(len(d)), "trained_seasons": "2001–2024"}
    R = pd.DataFrame(rows)
    print(R.to_string(index=False))
    export["validation"] = R.to_dict(orient="records")
    OUT.mkdir(exist_ok=True)
    json.dump(export, open(OUT / "ice_model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    R.to_csv(OUT / "ice_metrics.csv", index=False)
    # 4. признаки для бэкенда: все 12 постов, август–ноябрь 2016–2026
    b = f[(f.date.dt.year >= 2016) & f.date.dt.month.isin([8, 9, 10, 11])][["date", "river", "point"] + FEATURES]
    b.to_csv(OUT / "ice_features_backend.csv", index=False, float_format="%.5g")
    print(f"ice_features_backend.csv: {len(b)} строк, постов {b.point.nunique()}")


if __name__ == "__main__":
    main()
