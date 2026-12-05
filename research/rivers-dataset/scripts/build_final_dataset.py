"""Финальный датасет для ML: суточные ряды + признаки временного ряда + география.

Вход:  data/rivers/<river>/daily/<point>.csv, data/rivers/<river>/points.csv, data/static/geography.csv
Выход: data/final/daily_ml.csv   — строка = (точка, дата решения t), признаки на t, цели на t+h
       data/final/static_points.csv — статические признаки точки (география + гидрологические сигнатуры)

Правило против утечки: всё, что считается «по истории» (норма по дню года, сигнатуры),
считается только на годах обучения (TRAIN_END и раньше).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "final"
TRAIN_END = 2015          # нормы и сигнатуры — только по 1997–2015
HORIZONS = (7, 14, 30)    # горизонты прогноза, сутки
NAV_MONTHS = (6, 7, 8, 9) # даты решения, на которых меряем качество


def load_points() -> pd.DataFrame:
    rows = [pd.read_csv(p, encoding="utf-8-sig") for p in sorted((DATA / "rivers").glob("*/points.csv"))]
    pts = pd.concat(rows, ignore_index=True)
    return pts[pts["kind"] == "gauge"][["river", "point", "name_ru", "lat", "lon", "q_p20_jul_sep"]]


def signatures(q: pd.Series, area_km2: float) -> dict:
    """Гидрологические сигнатуры точки по годам обучения."""
    q = q[q.index.year <= TRAIN_END]
    runoff_mm_yr = q.mean() * 86400 * 365.25 / (area_km2 * 1e6) * 1000
    # константа рецессии: медиана -d ln Q / dt в июле–сентябре на днях спада
    lq = np.log(q.clip(lower=0.01))
    d = lq.diff()
    summer = d[(d.index.month >= 7) & (d.index.month <= 9) & (d < 0)]
    recession_k = float(-summer.median())
    # индекс «резкости» Richards–Baker
    rb = float(q.diff().abs().sum() / q.sum())
    peak_doy = float(q.groupby(q.index.year).idxmax().map(lambda t: t.dayofyear).mean())
    summer_share = float(q[(q.index.month >= 6) & (q.index.month <= 9)].sum() / q.sum())
    return {
        "runoff_mm_yr": round(runoff_mm_yr, 1),
        "recession_k_per_day": round(recession_k, 4),
        "flashiness_rb": round(rb, 4),
        "peak_doy_mean": round(peak_doy, 1),
        "summer_flow_share": round(summer_share, 3),
    }


def doy_climatology(s: pd.Series, how: str = "mean") -> pd.Series:
    """Норма по дню года (сезонная составляющая), сглаженная окном 15 сут, только годы обучения."""
    tr = s[s.index.year <= TRAIN_END]
    g = tr.groupby(tr.index.dayofyear)
    c = g.mean() if how == "mean" else g.quantile(0.2)
    c = c.reindex(range(1, 367)).interpolate()
    ext = pd.concat([c.iloc[-15:], c, c.iloc[:15]])
    return ext.rolling(15, center=True).mean().iloc[15:-15]


def build_point(pt: pd.Series, geo: pd.Series) -> tuple[pd.DataFrame, dict]:
    path = DATA / "rivers" / pt.river / "daily" / f"{pt.point}.csv"
    df = pd.read_csv(path, encoding="utf-8-sig", parse_dates=["date"]).set_index("date").sort_index()
    q = df["discharge_m3s"].astype(float)
    area = float(geo["catchment_area_km2"])

    sig = signatures(q, area)

    f = pd.DataFrame(index=df.index)
    f["river"], f["point"] = pt.river, pt.point
    doy = df.index.dayofyear
    # --- сезонность (календарь) ---
    f["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    f["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    # --- тренд (многолетний) ---
    f["year_idx"] = df.index.year - 1997

    # --- уровень ряда, нормированный на площадь (удельный сток, мм/сут) ---
    spec = q * 86400 / (area * 1e6) * 1000
    lspec = np.log(spec.clip(lower=1e-4))
    clim = doy_climatology(lspec)
    clim_d = pd.Series(clim.reindex(doy).values, index=df.index)
    f["lq_spec"] = lspec
    f["lq_clim"] = clim_d                    # сезонная норма на сегодня
    f["lq_anom"] = lspec - clim_d            # остаток = текущая аномалия
    for lag in (1, 7, 14, 30):
        f[f"lq_anom_lag{lag}"] = f["lq_anom"].shift(lag)
    f["lq_anom_ma7"] = f["lq_anom"].rolling(7).mean()
    f["lq_anom_ma30"] = f["lq_anom"].rolling(30).mean()
    f["lq_slope14"] = (lspec - lspec.shift(14)) / 14   # локальный тренд (скорость спада/подъёма)
    f["lq_slope3"] = (lspec - lspec.shift(3)) / 3

    # --- погода (драйверы) ---
    f["precip_7d"] = df["precip_mm"].rolling(7).sum()
    f["precip_30d"] = df["precip_mm"].rolling(30).sum()
    f["precip_60d"] = df["precip_mm"].rolling(60).sum()
    f["rain_30d"] = df["rain_mm"].rolling(30).sum()
    pclim = doy_climatology(df["precip_mm"].rolling(30).sum())
    f["precip_30d_anom"] = f["precip_30d"] - pclim.reindex(doy).values
    f["t2m_ma7"] = df["t2m_mean_c"].rolling(7).mean()
    f["snow_depth_m"] = df["snow_depth_max_m"]
    # градусо-дни тепла с 1 апреля и снегопад за сезон с 1 октября
    year_start = df.index.to_series().apply(lambda t: pd.Timestamp(t.year, 4, 1))
    pos_t = df["t2m_mean_c"].clip(lower=0).where(df.index >= year_start, 0)
    f["thaw_degree_days"] = pos_t.groupby(df.index.year).cumsum()
    season = np.where(df.index.month >= 10, df.index.year + 1, df.index.year)
    f["snowfall_season_cm"] = df["snowfall_cm"].groupby(season).cumsum()
    f["wind_max_ma7"] = df["wind_max_ms"].rolling(7).mean()

    # --- статика ---
    for k in ("lat", "lon"):
        f[k] = pt[k]
    for k in ("catchment_area_km2", "basin_area_km2", "river_length_km", "gauge_elev_m", "guaranteed_depth_cm"):
        f[k] = geo[k]
    f["log_area"] = np.log10(area)
    for k, v in sig.items():
        f[k] = v

    # --- цели ---
    low_thr = q[(q.index.year <= TRAIN_END) & (q.index.month.isin([7, 8, 9]))].quantile(0.2)
    for h in HORIZONS:
        f[f"y_lq_spec_h{h}"] = lspec.shift(-h)
        f[f"y_lq_anom_h{h}"] = f["lq_anom"].shift(-h)
        f[f"y_q_m3s_h{h}"] = q.shift(-h)
        f[f"y_low_h{h}"] = (q.shift(-h) < low_thr).astype(float).where(q.shift(-h).notna())
    f["q_m3s"] = q
    f["low_thr_m3s"] = low_thr
    sig_row = {"river": pt.river, "point": pt.point, **sig, "low_thr_m3s": round(float(low_thr), 1)}
    return f, sig_row


def main() -> int:
    pts = load_points()
    geo = pd.read_csv(DATA / "static" / "geography.csv", encoding="utf-8").set_index(["river", "point"])
    frames, sigs = [], []
    for _, pt in pts.iterrows():
        g = geo.loc[(pt.river, pt.point)]
        f, s = build_point(pt, g)
        frames.append(f)
        sigs.append(s)
    daily = pd.concat(frames).reset_index().rename(columns={"index": "date"})
    daily = daily.dropna(subset=["lq_anom_lag30", "precip_60d"])
    OUT.mkdir(parents=True, exist_ok=True)
    daily.to_csv(OUT / "daily_ml.csv", index=False, float_format="%.5g")
    static = geo.reset_index().merge(pd.DataFrame(sigs), on=["river", "point"], how="left")
    static.to_csv(OUT / "static_points.csv", index=False)
    print(f"daily_ml.csv: {len(daily)} строк, {daily.shape[1]} столбцов, точек {daily.point.nunique()}")
    print(static[["river", "point", "catchment_area_km2", "runoff_mm_yr", "recession_k_per_day", "flashiness_rb", "peak_doy_mean", "low_thr_m3s"]].to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
