"""ЭКСПЕРИМЕНТ: подбор модели речного льда. Итоговая модель воды не меняется.

Цель — даты ледостава и вскрытия MODIS (Qiu et al., 2026) на 9 постах, гидрологические годы 2001–2024.
Признаки — data/ice/ice_features.csv (ERA5 + GloFAS, только прошлое).

Часть A. Прогноз ДАТЫ ледостава (выпуск 15 сентября) и вскрытия (выпуск 15 апреля):
  климатология, физика (градусо-дни) с параметрами по умолчанию, откалиброванная физика,
  физика с течением, гребневая регрессия, градиентный бустинг.
  Физика в режиме прогноза: фактическая погода до даты выпуска, дальше — климатическая норма.
  Проверка: годы 2010–2024 по расширяющемуся окну + перенос на пост, которого модель не видела.
Часть B. Суточный сигнал «ледостав в ближайшие h суток» (h = 14, 30), даты решения 15.08–31.10:
  климатология, физическое правило, логистическая регрессия, бустинг. Метрики как у модели воды.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
import ml_pipeline as M  # noqa: E402  (метрики тревог те же, что у модели воды)

ROOT = Path(__file__).resolve().parents[1]
ICE = ROOT / "data/ice"
TEST_YEARS = range(2010, 2025)
GB = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=20, random_state=0)
ISSUE = {"freezeup": (9, 15), "breakup": (4, 15)}
DATE_FEATS = ["water_temp_proxy_c", "t2m_ma14", "t2m_ma30", "t2m_anom_14", "cooling_rate_14d", "q_rel_autumn",
              "snow_depth_m", "afdd", "atdd", "lat", "log_area", "rel_velocity", "diurnal_range_7d"]
ALARM_FEATS = ["water_temp_proxy_c", "t2m_ma7", "t2m_ma14", "t2m_ma30", "t2m_anom_14", "cooling_rate_14d",
               "frost_days_14", "afdd", "snowfall_7d", "wind_x_frost_7d", "diurnal_range_7d", "rel_velocity",
               "q_rel_autumn", "doy_sin", "doy_cos", "lat", "log_area", "days_to_clim_zero"]


def load():
    f = pd.read_csv(ICE / "ice_features.csv", parse_dates=["date"])
    lab = pd.read_csv(ICE / "modis_ice_dates.csv", parse_dates=["freezeup_date", "breakup_date"])
    lab = lab[lab.freezeup.between(1, 150) | lab.breakup.between(150, 330)]
    return f, lab


# ---------------- физика в режиме прогноза ----------------
def trajectory(g: pd.DataFrame, issue: pd.Timestamp, kind: str) -> np.ndarray:
    """Накопленные градусо-дни после даты выпуска: до выпуска — факт, после — климатическая норма.
    Ледостав: AFDD после остывания воды (вода догоняет воздух с τ = 6 сут). Вскрытие: ATDD."""
    g = g[g.date >= issue - pd.Timedelta(days=1)]
    T = g.t2m_clim.to_numpy()[1:]
    if kind == "freezeup":
        acc, w = float(g.afdd.iloc[0]), float(g.water_temp_proxy_c.iloc[0])
        out = np.empty(len(T))
        for i, t in enumerate(T):
            w = max(w + (t - w) / 6.0, 0.0)
            if w <= 0.05 and t < 0:
                acc += -t
            out[i] = acc
        return out
    return float(g.atdd.iloc[0]) + np.cumsum(np.clip(T, 0, None))


def crossing(traj: np.ndarray, thr: float) -> int:
    i = int(np.searchsorted(traj, thr, side="left"))
    return i + 1 if i < len(traj) else 150


def date_part(f: pd.DataFrame, lab: pd.DataFrame, kind: str) -> pd.DataFrame:
    mo, dd = ISSUE[kind]
    col = f"{kind}_date"
    rows = []
    lab = lab.dropna(subset=[col])
    for _, r in lab.iterrows():
        issue = pd.Timestamp(r[col].year if kind == "breakup" else r[col].year, mo, dd)
        if kind == "freezeup" and r[col].month < 9:
            issue = pd.Timestamp(r[col].year - 1, mo, dd)
        g = f[(f.point == r.point) & (f.date >= issue - pd.Timedelta(days=1)) & (f.date <= issue + pd.Timedelta(days=150))]
        x = f[(f.point == r.point) & (f.date == issue)]
        if x.empty or g.empty:
            continue
        rows.append({"point": r.point, "hy": r.hy, "issue": issue, "target_days": (r[col] - issue).days,
                     **x[DATE_FEATS].iloc[0].to_dict(), "_traj": trajectory(g, issue, kind)})
    D = pd.DataFrame(rows)
    out = []
    grid_F = np.arange(20, 260, 10)
    grid_k = [0.0, 0.25, 0.5, 1.0, 1.5]
    grid_D = np.arange(50, 500, 10)

    def phys_pred(sub, params):
        if kind == "freezeup":
            F, k = params
            return np.array([crossing(t, F * v ** k) for t, v in zip(sub._traj, sub.rel_velocity)])
        return np.array([crossing(t, params[0]) for t in sub._traj])

    def fit_phys(tr, with_flow):
        best, bp = 1e9, None
        if kind == "freezeup":
            for F in grid_F:
                for k in (grid_k if with_flow else [0.0]):
                    e = np.mean(np.abs(phys_pred(tr, (F, k)) - tr.target_days))
                    if e < best:
                        best, bp = e, (F, k)
        else:
            for Dd in grid_D:
                e = np.mean(np.abs(phys_pred(tr, (Dd,)) - tr.target_days))
                if e < best:
                    best, bp = e, (Dd,)
        return bp

    for split in ("годы", "перенос на новый пост"):
        if split == "годы":
            folds = [(D[D.hy < ty], D[D.hy == ty]) for ty in TEST_YEARS]
        else:
            folds = [(D[D.point != p], D[D.point == p]) for p in D.point.unique()]
        for tr, te in folds:
            if te.empty or len(tr) < 20:
                continue
            te = te.copy()
            clim = tr.groupby("point").target_days.mean()
            te["climatology"] = [clim.get(p, tr.target_days.mean()) for p in te.point]
            te["physics_default"] = phys_pred(te, (100.0, 0.0) if kind == "freezeup" else (200.0,))
            pc = fit_phys(tr, False)
            te["physics_calibrated"] = phys_pred(te, pc)
            if kind == "freezeup":
                pf = fit_phys(tr, True)
                te["physics_flow"] = phys_pred(te, pf)
            rg = make_pipeline(StandardScaler(), Ridge(alpha=3.0)).fit(tr[DATE_FEATS], tr.target_days)
            te["ridge"] = rg.predict(te[DATE_FEATS])
            gb = HistGradientBoostingRegressor(**GB).fit(tr[DATE_FEATS], tr.target_days)
            te["gbm"] = gb.predict(te[DATE_FEATS])
            te["split"] = split
            out.append(te.drop(columns="_traj"))
    return pd.concat(out)


def summarize_dates(P: pd.DataFrame, kind: str) -> pd.DataFrame:
    models = [c for c in ("climatology", "physics_default", "physics_calibrated", "physics_flow", "ridge", "gbm") if c in P]
    rows = []
    for split, g in P.groupby("split"):
        for m in models:
            e = g[m] - g.target_days
            rows.append({"событие": kind, "проверка": split, "модель": m, "MAE_сут": round(e.abs().mean(), 1),
                         "смещение_сут": round(e.mean(), 1), "доля_±7_сут": round((e.abs() <= 7).mean(), 2), "n": len(g)})
    return pd.DataFrame(rows)


# ---------------- часть B: суточный сигнал ----------------
def alarm_part(f: pd.DataFrame, lab: pd.DataFrame) -> pd.DataFrame:
    f = f[f.point.isin(lab.point.unique())].copy()
    fz = lab.dropna(subset=["freezeup_date"]).set_index(["point", "hy"]).freezeup_date
    f["hy"] = np.where(f.date.dt.month >= 8, f.date.dt.year + 1, f.date.dt.year)  # ледостав осени года Y — гидрологический год Y+1
    f["fz"] = [fz.get((p, h), pd.NaT) for p, h in zip(f.point, f.hy)]
    f = f[(f.date.dt.month.isin([8, 9, 10])) & ~((f.date.dt.month == 8) & (f.date.dt.day < 15))]
    f = f.dropna(subset=["fz"])
    f = f[f.date < f.fz]                                       # только дни до ледостава
    f["days_left"] = (f.fz - f.date).dt.days
    # климатологический признак: сколько дней до перехода нормы температуры через 0
    clim0 = f.groupby("point").apply(lambda g: g.groupby(g.date.dt.dayofyear).t2m_clim.first())
    f["days_to_clim_zero"] = [next((d - doy for d in range(doy, 366) if clim0.get((p, d), 1) < 0), 60)
                              for p, doy in zip(f.point, f.date.dt.dayofyear)]
    f["year"] = f.hy
    rows = []
    for h in (14, 30):
        f["y"] = (f.days_left <= h).astype(float)
        parts = []
        for ty in TEST_YEARS:
            tr, te = f[f.year < ty], f[f.year == ty].copy()
            if te.empty:
                continue
            lr = make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=3000)).fit(tr[ALARM_FEATS], tr.y)
            te["logreg"] = lr.predict_proba(te[ALARM_FEATS])[:, 1]
            gb = HistGradientBoostingClassifier(**GB).fit(tr[ALARM_FEATS], tr.y)
            te["gbm"] = gb.predict_proba(te[ALARM_FEATS])[:, 1]
            cl = tr.groupby(["point", tr.date.dt.dayofyear]).y.mean()
            te["climatology"] = [cl.get((p, d), tr.y.mean()) for p, d in zip(te.point, te.date.dt.dayofyear)]
            # физическое правило: норма температуры уйдёт ниже нуля в пределах горизонта, а вода уже холодная
            te["physics_rule"] = ((te.days_to_clim_zero <= h) & (te.water_temp_proxy_c < 4)).astype(float)
            parts.append(te)
        P = pd.concat(parts)
        y = P.y.to_numpy()
        bs_c = np.mean((P.climatology - y) ** 2)
        for m, prob in (("climatology", True), ("physics_rule", False), ("logreg", True), ("gbm", True)):
            p = P[m].to_numpy()
            thr = M.best_threshold(y, p) if prob else 0.5
            sc = M.scores(y, p, thr, prob=prob)
            rows.append({"h": h, "модель": m, "ROC_AUC": round(roc_auc_score(y, p), 3) if prob else None,
                         "BSS": round(1 - np.mean((p - y) ** 2) / bs_c, 3) if prob else None,
                         "CSI": round(sc["CSI"], 3), "POD": round(sc["POD"], 3), "FAR": round(sc["FAR"], 3),
                         "REV_max": round(sc["REV_max"], 3), "порог": thr, "доля_событий": round(y.mean(), 3)})
        P.assign(h=h)[["point", "date", "hy", "y", "days_left", "climatology", "physics_rule", "logreg", "gbm"]] \
            .to_csv(ICE / f"ice_alarm_predictions_h{h}.csv", index=False)
    return pd.DataFrame(rows)


def main() -> None:
    f, lab = load()
    res = []
    for kind in ("freezeup", "breakup"):
        P = date_part(f, lab, kind)
        P.to_csv(ICE / f"ice_date_predictions_{kind}.csv", index=False)
        res.append(summarize_dates(P, kind))
    R = pd.concat(res)
    print("Часть A. Прогноз даты (ледостав — выпуск 15.09, вскрытие — выпуск 15.04):")
    print(R.to_string(index=False))
    R.to_csv(ICE / "ice_date_models.csv", index=False)
    A = alarm_part(f, lab)
    print("\nЧасть B. Суточный сигнал «ледостав в ближайшие h суток» (15.08–31.10, проверка по годам 2010–2024):")
    print(A.to_string(index=False))
    A.to_csv(ICE / "ice_alarm_models.csv", index=False)


if __name__ == "__main__":
    main()
