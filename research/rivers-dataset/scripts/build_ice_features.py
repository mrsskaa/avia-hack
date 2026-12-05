"""Ледовые признаки для всех постов из уже имеющихся данных (ERA5 + GloFAS). ЭКСПЕРИМЕНТ.

Ничего не меняет в итоговой модели воды. Выход: data/ice/ice_features.csv
Все признаки причинные: на дату t используются только данные до t включительно.

Физика (кратко):
  • вода догоняет воздух с запаздыванием τ, которое растёт с расходом (больше воды — дольше остывает);
  • мороз «работает» на лёд после того, как вода остыла до 0 °C;
  • на быстром течении ледостав требует больше мороза (перемешивание, шуга, порог скорости);
  • толщина льда по Стефану h = α·√AFDD, снег утепляет и уменьшает α;
  • весной лёд тает от градусо-дней тепла, механическое вскрытие — по резкому росту расхода.
Параметры физики здесь заданы по умолчанию; калибровка — в experiment_ice.py по датам MODIS.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/ice"
OUT.mkdir(parents=True, exist_ok=True)

TAU0, GAMMA = 6.0, 0.3          # постоянная времени остывания воды, сут; зависимость от расхода
ALPHA0, BETA_SNOW = 2.0, 1.5     # Стефан, см/√(°C·сут); ослабление снегом (на 1 м снега)
VEL_EXP = 0.3                    # скорость ~ Q^0.3 (гидравлическая геометрия на створе)


def season_of(d: pd.Series) -> pd.Series:
    """Ледовый сезон: с 1 августа по 31 июля (сезон 2010 = авг 2009 — июл 2010)."""
    return np.where(d.dt.month >= 8, d.dt.year + 1, d.dt.year)


def point_features(df: pd.DataFrame, area_km2: float, lat: float) -> pd.DataFrame:
    df = df.sort_values("date").reset_index(drop=True)
    T = df.t2m_mean_c.to_numpy(float)
    Q = df.discharge_m3s.to_numpy(float)
    snow = df.snow_depth_max_m.fillna(0).to_numpy(float)
    season = season_of(df.date)
    autumn = df.date.dt.month.isin([9, 10, 11])
    q_ref_autumn = np.nanmedian(Q[autumn.to_numpy() & (df.date.dt.year <= 2015).to_numpy()])
    q_winter_min = pd.Series(Q).groupby(season).transform(lambda s: s.expanding().min()).to_numpy()

    n = len(df)
    tw = np.zeros(n); afdd = np.zeros(n); atdd = np.zeros(n); h = np.zeros(n)
    rel_v = np.clip(Q / q_ref_autumn, 0.05, 20) ** VEL_EXP
    cur_season, w = None, 4.0
    for i in range(n):
        if season[i] != cur_season:                       # новый сезон: сброс накоплений
            cur_season, a_f, a_t, hh = season[i], 0.0, 0.0, 0.0
        tau = TAU0 * max(Q[i] / q_ref_autumn, 0.1) ** GAMMA if np.isfinite(Q[i]) else TAU0
        w = max(w + (T[i] - w) / tau, 0.0)
        tw[i] = w
        if w <= 0.05 and T[i] < 0:
            a_f += -T[i]
        month = df.date.iat[i].month
        if month in (3, 4, 5, 6, 7) and T[i] > 0:
            a_t += T[i]
        alpha = ALPHA0 / (1 + BETA_SNOW * snow[i])
        grow = alpha * np.sqrt(a_f)
        melt = 0.6 * a_t                                   # см на градусо-сутки тепла
        hh = max(grow - melt, 0.0)
        afdd[i], atdd[i], h[i] = a_f, a_t, hh

    f = pd.DataFrame({"date": df.date})
    f["ice_season"] = season
    f["water_temp_proxy_c"] = tw.round(2)
    f["afdd"] = afdd.round(1)
    f["atdd"] = atdd.round(1)
    f["ice_thickness_est_cm"] = h.round(1)
    f["rel_velocity"] = rel_v.round(3)
    f["q_rel_autumn"] = (Q / q_ref_autumn).round(3)
    f["q_rise_vs_winter_min"] = (Q / np.maximum(q_winter_min, 1e-3)).round(3)
    f["t2m_ma7"] = pd.Series(T).rolling(7).mean().round(2)
    f["t2m_ma14"] = pd.Series(T).rolling(14).mean().round(2)
    f["t2m_ma30"] = pd.Series(T).rolling(30).mean().round(2)
    f["cooling_rate_14d"] = (pd.Series(tw).diff(14) / 14).round(3)
    f["frost_days_14"] = pd.Series((T < 0).astype(float)).rolling(14).sum()
    f["snowfall_7d"] = df.snowfall_cm.rolling(7).sum().round(1)
    f["snow_depth_m"] = snow.round(3)
    f["wind_x_frost_7d"] = (df.wind_max_ms * np.clip(-T, 0, None)).rolling(7).mean().round(2)
    f["diurnal_range_7d"] = (df.t2m_max_c - df.t2m_min_c).rolling(7).mean().round(2)
    doy = df.date.dt.dayofyear
    f["doy_sin"], f["doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    f["lat"], f["log_area"] = lat, np.log10(area_km2)
    # климатическая норма температуры на эту дату (только 1997–2015) и аномалия
    clim = pd.Series(T[(df.date.dt.year <= 2015).to_numpy()]).groupby(doy[(df.date.dt.year <= 2015).to_numpy()].to_numpy()).mean()
    clim = clim.reindex(range(1, 367)).interpolate().rolling(15, center=True, min_periods=1).mean()
    f["t2m_clim"] = clim.reindex(doy).to_numpy().round(2)
    f["t2m_anom_14"] = (f.t2m_ma14 - pd.Series(f.t2m_clim).rolling(14).mean()).round(2)
    return f


def main() -> None:
    geo = pd.read_csv(ROOT / "data/static/geography.csv").set_index("point")
    frames = []
    for p in sorted((ROOT / "data/rivers").glob("*/daily/*.csv")):
        pt = p.stem
        if pt not in geo.index or pd.isna(geo.loc[pt, "catchment_area_km2"]):
            continue
        df = pd.read_csv(p, encoding="utf-8-sig", parse_dates=["date"])
        if df.discharge_m3s.isna().all():
            continue
        pts = pd.read_csv(p.parent.parent / "points.csv", encoding="utf-8-sig").set_index("point")
        f = point_features(df, float(geo.loc[pt, "catchment_area_km2"]), float(pts.loc[pt, "lat"]))
        f.insert(1, "point", pt)
        f.insert(1, "river", p.parent.parent.name)
        frames.append(f)
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(OUT / "ice_features.csv", index=False)
    # физическая оценка дат ледостава и вскрытия по сезонам (до калибровки)
    rows = []
    for (pt, s), g in out.groupby(["point", "ice_season"]):
        on = g[g.ice_thickness_est_cm > 5]
        if on.empty or len(g) < 300:
            continue
        rows.append({"point": pt, "season": s, "freezeup_phys": on.date.iloc[0].date(),
                     "breakup_phys": g[(g.date > on.date.iloc[0]) & (g.ice_thickness_est_cm <= 0)].date.min()})
    phys = pd.DataFrame(rows)
    phys.to_csv(OUT / "ice_dates_physics_default.csv", index=False)
    print(f"ice_features.csv: {len(out)} строк, {out.point.nunique()} постов")
    phys["fz_doy"] = pd.to_datetime(phys.freezeup_phys).dt.dayofyear
    phys["bk_doy"] = pd.to_datetime(phys.breakup_phys).dt.dayofyear
    print(phys.groupby("point")[["fz_doy", "bk_doy"]].agg(["mean", "std"]).round(1).to_string())


if __name__ == "__main__":
    main()
