"""Сравнение подходов по метрике решения: предупреждение о маловодье.

Событие: в ближайшие h суток расход хотя бы раз опустится ниже порога маловодья
(p20 расхода июль–сентябрь по годам обучения). Даты решения — июнь–август,
фолды — годы 2016–2026, обучение на годах раньше тестового (расширяющееся окно).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data/final/daily_ml.csv", parse_dates=["date"]).sort_values(["point", "date"])
df["year"], df["month"] = df.date.dt.year, df.date.dt.month
df["lthr"] = np.log(df.low_thr_m3s * 86400 / (df.catchment_area_km2 * 1e6) * 1000)
df["margin"] = df.lq_spec - df.lthr          # запас до порога в лог-единицах

TS = ["lq_anom", "lq_anom_lag7", "lq_anom_lag14", "lq_anom_lag30", "lq_anom_ma7", "lq_anom_ma30",
      "lq_slope14", "lq_slope3", "lq_clim", "doy_sin", "doy_cos", "year_idx", "margin"]
WX = ["precip_7d", "precip_30d", "precip_60d", "rain_30d", "precip_30d_anom", "t2m_ma7",
      "snow_depth_m", "thaw_degree_days", "snowfall_season_cm", "wind_max_ma7"]
GEO = ["lat", "lon", "log_area", "gauge_elev_m", "runoff_mm_yr", "recession_k_per_day",
       "flashiness_rb", "peak_doy_mean", "summer_flow_share"]
F = TS + WX + GEO
GB = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=50, random_state=0)

rows = []
for h in (7, 14, 30):
    # цель: минимум расхода на (t, t+h] ниже порога
    fwd_min = df.groupby("point").q_m3s.transform(lambda s: s[::-1].rolling(h, min_periods=h).min()[::-1].shift(-1))
    df["y"] = (fwd_min < df.low_thr_m3s).astype(float).where(fwd_min.notna())
    # «физика»: экстраполяция спада ln Q_{t+s} = ln Q_t - k*s; запас к концу горизонта
    df["rec_margin"] = df.margin - df.recession_k_per_day * h
    d = df.dropna(subset=["y"])
    for ty in range(2016, 2027):
        tr = d[(d.year < ty) & (d.date + pd.Timedelta(days=h + 1) < pd.Timestamp(ty, 1, 1))]
        te = d[(d.year == ty) & d.month.isin([6, 7, 8])]
        if te.empty or te.y.nunique() < 2:
            continue
        scores = {
            "сегодня ниже порога (персистентность)": -te.margin,
            "физика: экстраполяция спада": -te.rec_margin,
        }
        lr = make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=2000))
        lr.fit(tr[F + ["rec_margin"]], tr.y)
        scores["логистическая регрессия"] = lr.predict_proba(te[F + ["rec_margin"]])[:, 1]
        gbc = HistGradientBoostingClassifier(**GB).fit(tr[F + ["rec_margin"]], tr.y)
        scores["бустинг-классификатор"] = gbc.predict_proba(te[F + ["rec_margin"]])[:, 1]
        gbc2 = HistGradientBoostingClassifier(**GB).fit(tr[TS + WX + ["rec_margin"]], tr.y)
        scores["бустинг-классификатор без географии"] = gbc2.predict_proba(te[TS + WX + ["rec_margin"]])[:, 1]
        # гибрид: бустинг учит поправку к физике (остаток лог-расхода)
        target = tr.groupby("point").lq_spec.shift(0)  # placeholder to keep index
        y_tr = (tr.margin + (tr.groupby("point").lq_spec.shift(-h) - tr.lq_spec)).dropna()
        resid = y_tr - tr.loc[y_tr.index, "rec_margin"]
        gbr = HistGradientBoostingRegressor(loss="quantile", quantile=0.2, **GB)
        gbr.fit(tr.loc[y_tr.index, F], resid)
        scores["гибрид: физика + бустинг на остатке (q20)"] = -(te.rec_margin + gbr.predict(te[F]))
        for name, s in scores.items():
            rows.append({"h": h, "year": ty, "model": name, "y": te.y.to_numpy(), "s": np.asarray(s), "point": te.point.to_numpy()})


def agg(group):
    y = np.concatenate([g["y"] for g in group])
    s = np.concatenate([g["s"] for g in group])
    out = {"ROC_AUC": roc_auc_score(y, s), "PR_AUC": average_precision_score(y, s), "доля событий": y.mean()}
    # recall при доле ложных тревог 10%
    neg = np.sort(s[y == 0])
    thr = neg[int(0.9 * len(neg))]
    out["recall@FPR10%"] = (s[y == 1] > thr).mean()
    return out


res = {}
for (h, m) in sorted({(r["h"], r["model"]) for r in rows}):
    res[(h, m)] = agg([r for r in rows if r["h"] == h and r["model"] == m])
tab = pd.DataFrame(res).T.round(3)
tab.index.names = ["h", "model"]
print(tab.sort_index(level=0).to_string())
tab.to_csv(ROOT / "data/final/experiment_alarm.csv")
