"""Сравнение моделей прогноза расхода на горизонтах 7/14/30 сут (лекция 4: expanding window CV).

Цель: аномалия log удельного стока на t+h (остаток после сезонной нормы).
Оценка: только даты решения в навигацию (июнь–сентябрь), фолды = годы 2016–2026,
обучение на всех годах раньше тестового (расширяющееся окно).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data/final/daily_ml.csv", parse_dates=["date"])
df["year"] = df.date.dt.year
df["month"] = df.date.dt.month

TS = ["lq_anom", "lq_anom_lag7", "lq_anom_lag14", "lq_anom_lag30", "lq_anom_ma7", "lq_anom_ma30",
      "lq_slope14", "lq_slope3", "lq_clim", "doy_sin", "doy_cos", "year_idx"]
WX = ["precip_7d", "precip_30d", "precip_60d", "rain_30d", "precip_30d_anom", "t2m_ma7",
      "snow_depth_m", "thaw_degree_days", "snowfall_season_cm", "wind_max_ma7"]
GEO = ["lat", "lon", "log_area", "gauge_elev_m", "runoff_mm_yr", "recession_k_per_day",
       "flashiness_rb", "peak_doy_mean", "summer_flow_share"]

MODELS = {
    "climatology": None,
    "persistence": None,
    "ridge_ts": ("ridge", TS),
    "gbm_ts": ("gbm", TS),
    "gbm_ts_wx": ("gbm", TS + WX),
    "gbm_ts_wx_geo": ("gbm", TS + WX + GEO),
}


def fit_predict(kind, feats, tr, te, ycol, loss="squared_error", q=None):
    if kind == "ridge":
        m = Ridge(alpha=1.0).fit(tr[feats], tr[ycol])
    else:
        kw = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=50, random_state=0)
        m = HistGradientBoostingRegressor(loss=loss, quantile=q, **kw) if q else HistGradientBoostingRegressor(**kw)
        m.fit(tr[feats], tr[ycol])
    return m.predict(te[feats])


rows, interval_rows = [], []
for h in (7, 14, 30):
    y = f"y_lq_anom_h{h}"
    d = df.dropna(subset=[y])
    clim_h = d[f"y_lq_spec_h{h}"] - d[y]  # сезонная норма на дату t+h
    for test_year in range(2016, 2027):
        tr = d[(d.year < test_year) & (d.date + pd.Timedelta(days=h) < pd.Timestamp(test_year, 1, 1))]
        te = d[(d.year == test_year) & d.month.isin([6, 7, 8, 9])]
        if te.empty:
            continue
        for name, spec in MODELS.items():
            if name == "climatology":
                pred = np.zeros(len(te))
            elif name == "persistence":
                pred = te["lq_anom"].to_numpy()
            else:
                pred = fit_predict(spec[0], spec[1], tr, te, y)
            lq_pred = clim_h.loc[te.index] + pred
            q_pred = np.exp(lq_pred)
            q_true = np.exp(te[f"y_lq_spec_h{h}"])
            out = te[["river", "point"]].copy()
            out["model"], out["h"], out["year"] = name, h, test_year
            out["abs_err_log"] = np.abs(lq_pred - te[f"y_lq_spec_h{h}"])
            out["q_true"], out["q_pred"] = q_true, q_pred
            # направление: вырастет ли сток относительно сегодня
            out["dir_ok"] = (np.sign(lq_pred - te["lq_spec"]) == np.sign(te[f"y_lq_spec_h{h}"] - te["lq_spec"]))
            # маловодье: q(t+h) ниже порога p20 июль–сентябрь
            thr = te["low_thr_m3s"] * 86400 / (te["catchment_area_km2"] * 1e6) * 1000
            out["low_true"] = te[f"y_low_h{h}"].to_numpy()
            out["low_pred"] = (q_pred < thr).astype(float).to_numpy()
            rows.append(out)
        if h == 30:
            lo = fit_predict("gbm", TS + WX + GEO, tr, te, y, loss="quantile", q=0.1)
            hi = fit_predict("gbm", TS + WX + GEO, tr, te, y, loss="quantile", q=0.9)
            interval_rows.append(pd.DataFrame({"inside": (te[y] >= lo) & (te[y] <= hi), "width": hi - lo}))

res = pd.concat(rows)


def nse(g):
    return 1 - ((g.q_true - g.q_pred) ** 2).sum() / ((g.q_true - g.q_true.mean()) ** 2).sum()


def summary(g):
    tp = ((g.low_pred == 1) & (g.low_true == 1)).sum()
    fn = ((g.low_pred == 0) & (g.low_true == 1)).sum()
    fp = ((g.low_pred == 1) & (g.low_true == 0)).sum()
    return pd.Series({
        "MAE_log": g.abs_err_log.mean(),
        "NSE_q": g.groupby("point").apply(nse).mean(),
        "dir_acc": g.dir_ok.mean(),
        "low_recall": tp / max(tp + fn, 1),
        "low_precision": tp / max(tp + fp, 1),
    })


tab = res.groupby(["h", "model"]).apply(summary).round(3)
print(tab.to_string())
print("\nПо точкам, h=30, MAE_log:")
print(res[res.h == 30].groupby(["point", "model"]).abs_err_log.mean().unstack().round(3).to_string())
iv = pd.concat(interval_rows)
print(f"\nИнтервал 10–90%, h=30: покрытие {iv.inside.mean():.2f} (цель 0.80), средняя ширина {iv.width.mean():.2f} log")

# Leave-one-river-out: помогает ли география переносить модель на новую реку
print("\nLeave-one-river-out, h=30, MAE_log (обучение на других реках, все годы):")
y = "y_lq_anom_h30"
d = df.dropna(subset=[y])
lr = []
for river in d.river.unique():
    tr, te = d[d.river != river], d[(d.river == river) & d.month.isin([6, 7, 8, 9])]
    clim_h = te["y_lq_spec_h30"] - te[y]
    r = {"river": river, "climatology": np.abs(te[y]).mean(), "persistence": np.abs(te[y] - te.lq_anom).mean()}
    for name, feats in (("gbm_ts_wx", TS + WX), ("gbm_ts_wx_geo", TS + WX + GEO)):
        r[name] = np.abs(fit_predict("gbm", feats, tr, te, y) - te[y]).mean()
    lr.append(r)
print(pd.DataFrame(lr).round(3).to_string(index=False))
res.to_csv(ROOT / "data/final/experiment_predictions.csv", index=False, float_format="%.4g")
tab.to_csv(ROOT / "data/final/experiment_summary.csv")
