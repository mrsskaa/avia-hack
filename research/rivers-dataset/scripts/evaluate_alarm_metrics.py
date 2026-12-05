"""Оценка модели предупреждения о маловодье набором метрик для систем раннего предупреждения.

Метрики:
  REV (Relative Economic Value, Richardson 2000) — доля максимально возможной экономии,
      которую даёт прогноз пользователю с отношением стоимости мер к потерям C/L.
  BSS (Brier Skill Score) — качество вероятностей против климатологии (частота события
      по точке и месяцу на годах обучения).
  Надёжность (reliability) — совпадают ли предсказанные вероятности с наблюдаемой частотой.
  POD / FAR / CSI / Peirce — таблица сопряжённости при выбранном пороге тревоги.
  Lead time — за сколько суток до первого дня маловодья в сезоне модуль поднял тревогу.

Валидация: расширяющееся окно, тестовые годы 2016–2026, даты решения июнь–август.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/final"
df = pd.read_csv(OUT / "daily_ml.csv", parse_dates=["date"]).sort_values(["point", "date"]).reset_index(drop=True)
df["year"], df["month"] = df.date.dt.year, df.date.dt.month
df["lthr"] = np.log(df.low_thr_m3s * 86400 / (df.catchment_area_km2 * 1e6) * 1000)
df["margin"] = df.lq_spec - df.lthr

TS = ["lq_anom", "lq_anom_lag7", "lq_anom_lag14", "lq_anom_lag30", "lq_anom_ma7", "lq_anom_ma30",
      "lq_slope14", "lq_slope3", "lq_clim", "doy_sin", "doy_cos", "year_idx", "margin"]
WX = ["precip_7d", "precip_30d", "precip_60d", "rain_30d", "precip_30d_anom", "t2m_ma7",
      "snow_depth_m", "thaw_degree_days", "snowfall_season_cm", "wind_max_ma7"]
GEO = ["lat", "lon", "log_area", "gauge_elev_m", "runoff_mm_yr", "recession_k_per_day",
       "flashiness_rb", "peak_doy_mean", "summer_flow_share"]
ALARM_P = 0.5
CL_GRID = np.round(np.arange(0.02, 0.92, 0.02), 2)


def contingency(y, warn):
    a = int(((warn == 1) & (y == 1)).sum()); b = int(((warn == 1) & (y == 0)).sum())
    c = int(((warn == 0) & (y == 1)).sum()); d = int(((warn == 0) & (y == 0)).sum())
    return a, b, c, d


def rev_binary(y, warn, cl):
    """Richardson (2000): V = (E_clim - E_fc) / (E_clim - E_perfect), потери L = 1, меры C = cl."""
    a, b, c, d = contingency(y, warn)
    n = a + b + c + d
    s = (a + c) / n
    e_clim = min(cl, s)
    e_perf = s * cl
    e_fc = (a + b) / n * cl + c / n
    return (e_clim - e_fc) / (e_clim - e_perf) if e_clim > e_perf else np.nan


def rev_prob(y, p, cl):
    """Для вероятностного прогноза пользователь действует при p >= C/L (оптимальный порог)."""
    return rev_binary(y, (p >= cl).astype(int), cl)


def lead_times(frame, score_col, alarm):
    """Для каждой пары (точка, год): первый день, когда расход ушёл ниже порога (июнь–сентябрь),
    и первый день тревоги в окне 45 суток до него."""
    res = []
    for (pt, yr), g in frame.groupby(["point", "year"]):
        g = g.sort_values("date")
        below = g[(g.q_m3s < g.low_thr_m3s) & g.month.isin([6, 7, 8, 9]) & (g.date >= f"{yr}-06-15")]
        if below.empty:
            continue
        spring = g[g.month.isin([5, 6, 7])]
        peak = spring.loc[spring.q_m3s.idxmax(), "date"]
        below = below[below.date > peak]
        if below.empty:
            continue
        t0 = below.date.iloc[0]
        # тревоги считаем только после весеннего пика: до него низкий расход — это зимняя межень
        win = g[(g.date >= max(t0 - pd.Timedelta(days=45), peak)) & (g.date <= t0)]
        al = win[win[score_col] >= alarm]
        res.append({"point": pt, "year": yr, "event_day": t0.date().isoformat(),
                    "lead_days": int((t0 - al.date.iloc[0]).days) if len(al) else None, "peak": peak.date().isoformat()})
    return pd.DataFrame(res)


summary, rev_rows, rel_rows, lead_rows = [], [], [], []
for h in (14, 30):
    fwd = df.groupby("point").q_m3s.transform(lambda s: s[::-1].rolling(h, min_periods=h).min()[::-1].shift(-1))
    df["y"] = (fwd < df.low_thr_m3s).astype(float).where(fwd.notna())
    df["rec_margin"] = df.margin - df.recession_k_per_day * h
    F = TS + WX + GEO + ["rec_margin"]
    d = df.dropna(subset=["y"])
    preds = []
    for ty in range(2016, 2027):
        tr = d[(d.year < ty) & (d.date + pd.Timedelta(days=h + 1) < pd.Timestamp(ty, 1, 1))]
        te = d[(d.year == ty) & d.month.isin([6, 7, 8])].copy()
        if te.empty:
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=2000)).fit(tr[F], tr.y)
        te["p_model"] = m.predict_proba(te[F])[:, 1]
        clim = tr[tr.month.isin([6, 7, 8])].groupby(["point", "month"]).y.mean()
        te["p_clim"] = [clim.get((p, mo), tr.y.mean()) for p, mo in zip(te.point, te.month)]
        te["p_persist"] = (te.margin < 0).astype(float)
        te["p_physics"] = (te.rec_margin < 0).astype(float)
        preds.append(te)
    P = pd.concat(preds)
    y = P.y.to_numpy()
    bs_clim = np.mean((P.p_clim - y) ** 2)
    for name, col in (("Логистическая модель", "p_model"), ("Климатология", "p_clim"),
                      ("Персистентность (сегодня ниже порога)", "p_persist"), ("Физика: экстраполяция спада", "p_physics")):
        p = P[col].to_numpy()
        warn = (p >= ALARM_P).astype(int)
        a, b, c, dd = contingency(y, warn)
        pod = a / (a + c); far = b / max(a + b, 1); pofd = b / (b + dd)
        bs = np.mean((p - y) ** 2)
        summary.append({
            "h": h, "model": name,
            "BSS_vs_clim": round(1 - bs / bs_clim, 3),
            "ROC_AUC": round(roc_auc_score(y, p), 3) if len(np.unique(p)) > 2 else None,
            "POD": round(pod, 3), "FAR": round(far, 3), "CSI": round(a / (a + b + c), 3),
            "Peirce": round(pod - pofd, 3),
            "REV@C/L=0.1": round(rev_prob(y, p, 0.1) if col in ("p_model", "p_clim") else rev_binary(y, warn, 0.1), 3),
            "REV@C/L=0.3": round(rev_prob(y, p, 0.3) if col in ("p_model", "p_clim") else rev_binary(y, warn, 0.3), 3),
            "REV_max": round(np.nanmax([rev_prob(y, p, cl) if col in ("p_model", "p_clim") else rev_binary(y, warn, cl) for cl in CL_GRID]), 3),
        })
        for cl in CL_GRID:
            v = rev_prob(y, p, cl) if col in ("p_model", "p_clim") else rev_binary(y, warn, cl)
            rev_rows.append({"h": h, "model": name, "cost_loss": cl, "REV": round(v, 4) if v == v else None})
    bins = np.linspace(0, 1, 11)
    P["bin"] = np.clip(np.digitize(P.p_model, bins) - 1, 0, 9)
    rel = P.groupby("bin").agg(p_mean=("p_model", "mean"), observed=("y", "mean"), n=("y", "size")).reset_index()
    rel["h"] = h
    rel_rows.append(rel)
    # lead time: прогон по всем дням июнь–сентябрь тестовых лет
    full = []
    for ty in range(2016, 2027):
        tr = d[(d.year < ty) & (d.date + pd.Timedelta(days=h + 1) < pd.Timestamp(ty, 1, 1))]
        te = df[(df.year == ty) & df.month.isin([4, 5, 6, 7, 8, 9])].dropna(subset=F).copy()
        m = make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=2000)).fit(tr[F], tr.y)
        te["p_model"] = m.predict_proba(te[F])[:, 1]
        te["p_persist"] = (te.margin < 0).astype(float)
        full.append(te)
    Fu = pd.concat(full)
    lm = lead_times(Fu, "p_model", ALARM_P).rename(columns={"lead_days": "lead_model"})
    lp = lead_times(Fu, "p_persist", 0.5).rename(columns={"lead_days": "lead_persist"})
    lt = lm.merge(lp, on=["point", "year", "event_day"])
    lt["h"] = h
    lead_rows.append(lt)

S = pd.DataFrame(summary)
print(S.to_string(index=False))
L = pd.concat(lead_rows)
print("\nLead time (сут до первого дня ниже порога), медиана / доля событий с тревогой заранее:")
for h, g in L.groupby("h"):
    print(f" h={h}: модель {g.lead_model.median():.0f} сут, предупреждено {g.lead_model.notna().mean():.0%}; "
          f"персистентность {g.lead_persist.fillna(0).median():.0f} сут")
R = pd.concat(rel_rows)
print("\nНадёжность (h=30):")
print(R[R.h == 30][["p_mean", "observed", "n"]].round(2).to_string(index=False))
S.to_csv(OUT / "metrics_summary.csv", index=False)
pd.DataFrame(rev_rows).to_csv(OUT / "metrics_rev_curve.csv", index=False)
R.to_csv(OUT / "metrics_reliability.csv", index=False)
L.to_csv(OUT / "metrics_lead_time.csv", index=False)
