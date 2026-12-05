"""Итоговый ML-пайплайн модуля «Риск-радар завоза».

Одно событие для модели, метрик и логистики:
    «в ближайшие h суток расход у поста хотя бы раз опустится ниже порога проходимости Q_nav».
Q_nav задаётся заранее одинаковым правилом для всех постов: 5-й процентиль расхода
июль–сентябрь по годам 1997–2015 (синтетическое допущение по ТЗ: привязки расхода к глубине
перекатов у нас нет). 2026 год в подборе порога и модели не участвует.

Шаги:
 1. Валидация расширяющимся окном 2016–2025: модель против климатологии, персистентности, физики.
 2. Порог тревоги выбирается на 2016–2025 по максимуму CSI (threat score): он учитывает
    и пропуски, и ложные тревоги. Скор Пирса для редкого события тянет порог вниз и даёт
    тревоги почти в каждом сезоне — для диспетчера это неприемлемо.
 3. Отложенный 2026 год: те же метрики на данных, которые модель не видела.
 4. Экспорт модели в JSON (среднее/масштаб, коэффициенты) — инференс в бэкенде без sklearn.
 5. Экспорт таблицы признаков для бэкенда.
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
FINAL = ROOT / "data/final"
OUT = ROOT / "model"
OUT.mkdir(exist_ok=True)

HORIZONS = (14, 30)
TRAIN_END = 2015
VAL_YEARS = range(2016, 2026)
HOLDOUT = 2026
DECISION_MONTHS = (6, 7, 8)
C_REG = 0.3
CL_GRID = np.round(np.arange(0.02, 0.92, 0.02), 2)

TS = ["lq_anom", "lq_anom_lag7", "lq_anom_lag14", "lq_anom_lag30", "lq_anom_ma7", "lq_anom_ma30",
      "lq_slope14", "lq_slope3", "lq_clim", "doy_sin", "doy_cos", "year_idx", "margin"]
WX = ["precip_7d", "precip_30d", "precip_60d", "rain_30d", "precip_30d_anom", "t2m_ma7",
      "snow_depth_m", "thaw_degree_days", "snowfall_season_cm", "wind_max_ma7"]
GEO = ["lat", "lon", "log_area", "gauge_elev_m", "runoff_mm_yr", "recession_k_per_day",
       "flashiness_rb", "peak_doy_mean", "summer_flow_share"]
FEATURES = TS + WX + GEO + ["rec_margin"]

FEATURE_RU = {
    "margin": "запас расхода до порога проходимости сегодня",
    "rec_margin": "запас к концу горизонта при обычном спаде воды",
    "lq_clim": "сезонная норма расхода на эту дату",
    "lq_anom": "отклонение расхода от нормы сегодня",
    "lq_anom_ma7": "отклонение от нормы за 7 суток",
    "lq_anom_ma30": "отклонение от нормы за 30 суток",
    "lq_anom_lag7": "отклонение от нормы неделю назад",
    "lq_anom_lag14": "отклонение от нормы 2 недели назад",
    "lq_anom_lag30": "отклонение от нормы месяц назад",
    "lq_slope14": "скорость спада/подъёма за 14 суток",
    "lq_slope3": "скорость спада/подъёма за 3 суток",
    "doy_sin": "сезон (синус дня года)", "doy_cos": "сезон (косинус дня года)",
    "year_idx": "многолетний тренд",
    "precip_7d": "осадки за 7 суток", "precip_30d": "осадки за 30 суток", "precip_60d": "осадки за 60 суток",
    "rain_30d": "дождь за 30 суток", "precip_30d_anom": "осадки за 30 суток относительно нормы",
    "t2m_ma7": "температура за 7 суток", "snow_depth_m": "высота снега",
    "thaw_degree_days": "тепло с 1 апреля (градусо-дни)", "snowfall_season_cm": "снегопад за зиму",
    "wind_max_ma7": "ветер за 7 суток",
    "lat": "широта", "lon": "долгота", "log_area": "площадь водосбора", "gauge_elev_m": "высота поста",
    "runoff_mm_yr": "годовой слой стока", "recession_k_per_day": "типичная скорость спада",
    "flashiness_rb": "резкость колебаний стока", "peak_doy_mean": "средний день пика половодья",
    "summer_flow_share": "доля летнего стока",
}


def load() -> pd.DataFrame:
    df = pd.read_csv(FINAL / "daily_ml.csv", parse_dates=["date"]).sort_values(["point", "date"]).reset_index(drop=True)
    df["year"], df["month"] = df.date.dt.year, df.date.dt.month
    tr = df[(df.year <= TRAIN_END) & df.month.isin([7, 8, 9])]
    q_nav = tr.groupby("point").q_m3s.quantile(0.05).round(0)
    df["q_nav_m3s"] = df.point.map(q_nav)
    l_nav = np.log(df.q_nav_m3s * 86400 / (df.catchment_area_km2 * 1e6) * 1000)
    df["margin"] = df.lq_spec - l_nav
    return df


def add_target(df: pd.DataFrame, h: int) -> pd.DataFrame:
    fwd = df.groupby("point").q_m3s.transform(lambda s: s[::-1].rolling(h, min_periods=h).min()[::-1].shift(-1))
    df["y"] = (fwd < df.q_nav_m3s).astype(float).where(fwd.notna())
    df["rec_margin"] = df.margin - df.recession_k_per_day * h
    return df


def fit(tr: pd.DataFrame):
    return make_pipeline(StandardScaler(), LogisticRegression(C=C_REG, max_iter=3000)).fit(tr[FEATURES], tr.y)


def train_slice(d: pd.DataFrame, test_year: int, h: int) -> pd.DataFrame:
    return d[(d.year < test_year) & (d.date + pd.Timedelta(days=h + 1) < pd.Timestamp(test_year, 1, 1))]


def contingency(y, w):
    return (int(((w == 1) & (y == 1)).sum()), int(((w == 1) & (y == 0)).sum()),
            int(((w == 0) & (y == 1)).sum()), int(((w == 0) & (y == 0)).sum()))


def rev(y, w, cl):
    a, b, c, d = contingency(y, w)
    n = a + b + c + d
    s = (a + c) / n
    e_clim, e_perf, e_fc = min(cl, s), s * cl, (a + b) / n * cl + c / n
    return (e_clim - e_fc) / (e_clim - e_perf) if e_clim > e_perf else np.nan


def scores(y, p, thr, prob=True):
    w = (p >= thr).astype(int)
    a, b, c, d = contingency(y, w)
    pod = a / max(a + c, 1); pofd = b / max(b + d, 1)
    curve = [rev(y, (p >= cl).astype(int) if prob else w, cl) for cl in CL_GRID]
    return {"POD": pod, "FAR": b / max(a + b, 1), "CSI": a / max(a + b + c, 1), "Peirce": pod - pofd,
            "ROC_AUC": roc_auc_score(y, p) if prob and len(np.unique(y)) > 1 else None,
            "REV_max": float(np.nanmax(curve)), "_curve": curve}


def best_threshold(y, p):
    grid = np.round(np.arange(0.05, 0.96, 0.01), 2)
    pk = [scores(y, p, t, prob=False)["CSI"] for t in grid]
    return float(grid[int(np.argmax(pk))])


def lead_times(frame: pd.DataFrame, col: str, thr: float) -> pd.DataFrame:
    """Первый день сезона после весеннего пика с Q < Q_nav и первая тревога до него (окно ≤ 45 сут)."""
    res = []
    for (pt, yr), g in frame.groupby(["point", "year"]):
        g = g.sort_values("date")
        spring = g[g.month.isin([5, 6, 7])]
        if spring.empty:
            continue
        peak = spring.loc[spring.q_m3s.idxmax(), "date"]
        ev = g[(g.date > peak) & (g.q_m3s < g.q_nav_m3s) & g.month.isin([6, 7, 8, 9])]
        if ev.empty:
            res.append({"point": pt, "year": yr, "event": False, "event_day": None, "lead_days": None,
                        "false_alarm_season": bool((g[(g.date > peak) & g.month.isin([6, 7, 8])][col] >= thr).any())})
            continue
        t0 = ev.date.iloc[0]
        win = g[(g.date >= max(t0 - pd.Timedelta(days=45), peak)) & (g.date <= t0)]
        al = win[win[col] >= thr]
        res.append({"point": pt, "year": yr, "event": True, "event_day": t0.date().isoformat(),
                    "lead_days": int((t0 - al.date.iloc[0]).days) if len(al) else 0, "false_alarm_season": False})
    return pd.DataFrame(res)


def main() -> None:
    base = load()
    report = {"q_nav_m3s": base.groupby("point").q_nav_m3s.first().to_dict(), "horizons": {}}
    summary_rows, curve_rows, rel_rows, lead_rows = [], [], [], []
    export = {"version": "risk-logit-1.0", "trained_until": None, "event": "min(Q, t+1..t+h) < Q_nav",
              "q_nav_rule": "5-й процентиль расхода июль–сентябрь, 1997–2015",
              "q_nav_m3s": report["q_nav_m3s"], "feature_labels_ru": FEATURE_RU, "models": {}}

    for h in HORIZONS:
        df = add_target(base.copy(), h)
        d = df.dropna(subset=["y"] + FEATURES)
        # ---------- 1. валидация 2016–2025 ----------
        parts = []
        for ty in list(VAL_YEARS) + [HOLDOUT]:
            tr = train_slice(d, ty, h)
            te = d[(d.year == ty) & d.month.isin(DECISION_MONTHS)].copy()
            m = fit(tr)
            te["p_model"] = m.predict_proba(te[FEATURES])[:, 1]
            clim = tr[tr.month.isin(DECISION_MONTHS)].groupby(["point", "month"]).y.mean()
            te["p_clim"] = [clim.get((p, mo), tr.y.mean()) for p, mo in zip(te.point, te.month)]
            te["p_persist"] = (te.margin < 0).astype(float)
            te["p_physics"] = (te.rec_margin < 0).astype(float)
            parts.append(te)
        P = pd.concat(parts)
        V, Hd = P[P.year < HOLDOUT], P[P.year == HOLDOUT]
        # ---------- 2. порог тревоги по валидации ----------
        thr = best_threshold(V.y.to_numpy(), V.p_model.to_numpy())
        thr_clim = best_threshold(V.y.to_numpy(), V.p_clim.to_numpy())
        for split, S in (("валидация 2016–2025", V), ("отложенный 2026", Hd)):
            y = S.y.to_numpy()
            bs_clim = np.mean((S.p_clim - y) ** 2)
            for name, col, t, prob in (("Логистическая модель", "p_model", thr, True),
                                       ("Климатология", "p_clim", thr_clim, True),
                                       ("Персистентность", "p_persist", 0.5, False),
                                       ("Физика: экстраполяция спада", "p_physics", 0.5, False)):
                p = S[col].to_numpy()
                sc = scores(y, p, t, prob)
                summary_rows.append({"h": h, "split": split, "model": name, "event_rate": round(y.mean(), 3),
                                     "BSS_vs_clim": round(1 - np.mean((p - y) ** 2) / bs_clim, 3),
                                     **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in sc.items() if k != "_curve"}})
                if split.startswith("валидация"):
                    curve_rows += [{"h": h, "model": name, "cost_loss": cl, "REV": None if np.isnan(r) else round(r, 4)}
                                   for cl, r in zip(CL_GRID, sc["_curve"])]
        bins = np.linspace(0, 1, 11)
        V = V.assign(bin=np.clip(np.digitize(V.p_model, bins) - 1, 0, 9))
        rel = V.groupby("bin").agg(p_mean=("p_model", "mean"), observed=("y", "mean"), n=("y", "size")).reset_index()
        rel_rows.append(rel.assign(h=h))
        # ---------- lead time по всем дням сезона ----------
        full = []
        for ty in list(VAL_YEARS) + [HOLDOUT]:
            m = fit(train_slice(d, ty, h))
            te = df[(df.year == ty) & df.month.isin([5, 6, 7, 8, 9])].dropna(subset=FEATURES).copy()
            te["p_model"] = m.predict_proba(te[FEATURES])[:, 1]
            te["p_persist"] = (te.margin < 0).astype(float)
            full.append(te)
        Fu = pd.concat(full)
        lm = lead_times(Fu, "p_model", thr)
        lp = lead_times(Fu, "p_persist", 0.5)[["point", "year", "lead_days"]].rename(columns={"lead_days": "lead_persist"})
        lt = lm.merge(lp, on=["point", "year"]).assign(h=h)
        lead_rows.append(lt)
        ev = lt[lt.event]
        report["horizons"][h] = {
            "alarm_threshold": thr,
            "lead_median_days": float(ev.lead_days.median()),
            "share_warned_ahead": float((ev.lead_days > 0).mean()),
            "persist_lead_median_days": float(ev.lead_persist.median()),
            "seasons_with_event": int(len(ev)), "seasons_total": int(len(lt)),
            "false_alarm_seasons_without_event": int(lt[~lt.event].false_alarm_season.sum()),
            "seasons_without_event": int((~lt.event).sum()),
        }
        # ---------- 4. итоговые модели ----------
        for tag, until in (("until_2025", "2025-11-30"), ("production", "2026-11-30")):
            tr = d[d.date < pd.Timestamp(until) - pd.Timedelta(days=h)]
            m = fit(tr)
            sc_, lr = m[0], m[-1]
            export["models"].setdefault(tag, {})[str(h)] = {
                "features": FEATURES, "mean": sc_.mean_.round(6).tolist(), "scale": sc_.scale_.round(6).tolist(),
                "coef": lr.coef_[0].round(6).tolist(), "intercept": round(float(lr.intercept_[0]), 6),
                "alarm_threshold": thr, "trained_rows": int(len(tr)), "trained_until": until,
            }
    export["trained_until"] = "2026-11-30"
    S = pd.DataFrame(summary_rows)
    print(S.to_string(index=False))
    print(json.dumps(report, ensure_ascii=False, indent=1))
    S.to_csv(OUT / "metrics_summary.csv", index=False)
    pd.DataFrame(curve_rows).to_csv(OUT / "metrics_rev_curve.csv", index=False)
    pd.concat(rel_rows).to_csv(OUT / "metrics_reliability.csv", index=False)
    pd.concat(lead_rows).to_csv(OUT / "metrics_lead_time.csv", index=False)
    json.dump(report, open(OUT / "metrics_report.json", "w"), ensure_ascii=False, indent=2)
    json.dump(export, open(OUT / "risk_model.json", "w"), ensure_ascii=False, indent=1)
    # ---------- 5. таблица признаков для бэкенда ----------
    feat = add_target(base.copy(), 30)
    cols = ["date", "river", "point", "q_m3s", "q_nav_m3s", "lq_clim", "catchment_area_km2"] + [c for c in FEATURES if c != "rec_margin"]
    sub = feat[(feat.year >= 2016) & feat.month.isin([4, 5, 6, 7, 8, 9, 10])][cols]
    sub.to_csv(OUT / "features_2016_2026.csv", index=False, float_format="%.5g")
    print(f"features_2016_2026.csv: {len(sub)} строк")


if __name__ == "__main__":
    main()
