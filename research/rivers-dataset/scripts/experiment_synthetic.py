"""Синтетические данные для обучения модели маловодья: что реально помогает.

Правило: синтетика добавляется ТОЛЬКО в обучение. Оценка — только на реальных годах 2016–2025
(расширяющееся окно, даты решения июнь–август), как в ml_pipeline.py.

Варианты:
  0. Только реальные данные (текущая модель).
  1. Изотоническая калибровка (без синтетики) — контроль: сколько прироста дала бы просто калибровка.
  2. «Сухие сезоны»: реальные летние сезоны со сдвигом расхода вниз и меньшими осадками,
     разметка физическим правилом (запас к концу горизонта < 0).
  3. Генератор погоды + концептуальная гидрологическая модель:
     - на каждом посту калибруется модель «снег (градусо-дни) → талая/дождевая вода →
       быстрый и медленный резервуары → расход» по реальному GloFAS 1997–2015;
     - синтетические годы собираются из реальной погоды: зима из одного года, лето из другого,
       осадки лета умножены на случайный множитель 0,6–1,2;
     - расход моделируется, из него считаются те же признаки и та же метка (Q < Q_nav).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
import build_final_dataset as B  # noqa: E402
import ml_pipeline as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RNG = np.random.default_rng(42)
N_RUNS = 3          # синтетических 19-летних прогонов на пост
TRAIN_YEARS = range(1997, M.TRAIN_END + 1)


# ---------------- концептуальная гидрологическая модель ----------------
def simulate(par: np.ndarray, w: pd.DataFrame) -> np.ndarray:
    """Суточный удельный сток (мм/сут). par = [ddf, alpha, k_fast, k_slow, et, gain]."""
    ddf, alpha, kf, ks, et, gain = par
    swe = s1 = 0.0
    s2 = 5.0
    out = np.empty(len(w))
    T, rain, snow = w.t2m_mean_c.to_numpy(), w.rain_mm.to_numpy(), w.snowfall_cm.to_numpy()
    for i in range(len(w)):
        swe += snow[i] * 1.0                     # 1 см снега ≈ 1 мм воды
        melt = min(swe, ddf * max(T[i], 0.0))
        swe -= melt
        inp = gain * (rain[i] + melt)
        loss = et * max(T[i], 0.0)
        s1 = max(s1 + alpha * inp - loss, 0.0)
        s2 += (1 - alpha) * inp
        qf, qs = kf * s1, ks * s2
        s1 -= qf; s2 -= qs
        out[i] = qf + qs
    return out


def calibrate(w: pd.DataFrame, spec_obs: np.ndarray) -> tuple[np.ndarray, float]:
    lo = np.array([1.0, 0.2, 0.02, 0.001, 0.0, 0.3])
    hi = np.array([8.0, 0.95, 0.3, 0.05, 0.5, 1.5])
    obs = np.log(np.clip(spec_obs, 1e-3, None))

    def loss(x):
        par = lo + (hi - lo) / (1 + np.exp(-x))
        sim = np.log(np.clip(simulate(par, w), 1e-3, None))
        return np.mean((sim[365:] - obs[365:]) ** 2)  # первый год — разгон

    best = min((minimize(loss, x0, method="Nelder-Mead", options={"maxiter": 600, "xatol": 1e-3, "fatol": 1e-5})
                for x0 in (np.zeros(6), RNG.normal(0, 1, 6))), key=lambda r: r.fun)
    par = lo + (hi - lo) / (1 + np.exp(-best.x))
    sim = np.log(np.clip(simulate(par, w), 1e-3, None))
    nse = 1 - np.sum((sim[365:] - obs[365:]) ** 2) / np.sum((obs[365:] - obs[365:].mean()) ** 2)
    return par, nse


def synthetic_runs(raw: pd.DataFrame, par: np.ndarray, area: float, n_runs: int) -> list[pd.DataFrame]:
    """Собираем годы из реальной погоды: зима (окт–апр) из года A, лето (май–сен) из года B."""
    raw = raw.set_index("date")
    years = [y for y in TRAIN_YEARS if y > 1997]
    runs = []
    for _ in range(n_runs):
        pieces = []
        for y in TRAIN_YEARS:
            ya, yb = RNG.choice(years), RNG.choice(years)
            mult = RNG.uniform(0.6, 1.2)
            win = raw.loc[f"{ya - 1}-10-01":f"{ya}-04-30"].copy()
            summ = raw.loc[f"{yb}-05-01":f"{yb}-09-30"].copy()
            for c in ("precip_mm", "rain_mm"):
                summ[c] = summ[c] * mult
            blk = pd.concat([win, summ])
            dates = pd.date_range(f"{y - 1}-10-01", periods=len(blk), freq="D")
            blk.index = dates[: len(blk)]
            pieces.append(blk)
        w = pd.concat(pieces)
        w = w[~w.index.duplicated()]
        spec = simulate(par, w)
        w["discharge_m3s"] = spec * area * 1e6 / 1000 / 86400
        w = w[w.index >= "1997-01-01"]
        runs.append(w.reset_index().rename(columns={"index": "date"}))
    return runs


def build_synthetic_features() -> tuple[pd.DataFrame, pd.DataFrame]:
    pts = B.load_points()
    geo = pd.read_csv(ROOT / "data/static/geography.csv").set_index(["river", "point"])
    real = M.load()
    static_cols = ["lat", "lon", "log_area", "gauge_elev_m", "runoff_mm_yr", "recession_k_per_day",
                   "flashiness_rb", "peak_doy_mean", "summer_flow_share", "catchment_area_km2"]
    static = real.groupby("point")[static_cols].first()
    tmp = Path(tempfile.mkdtemp())
    frames, report = [], []
    for _, pt in pts.iterrows():
        g = geo.loc[(pt.river, pt.point)]
        raw = pd.read_csv(ROOT / "data/rivers" / pt.river / "daily" / f"{pt.point}.csv", encoding="utf-8-sig", parse_dates=["date"])
        cal = raw[raw.date.dt.year.isin(TRAIN_YEARS)].reset_index(drop=True)
        area = float(g.catchment_area_km2)
        spec_obs = cal.discharge_m3s.to_numpy() * 86400 / (area * 1e6) * 1000
        par, nse = calibrate(cal, spec_obs)
        report.append({"point": pt.point, "NSE_log_калибровка": round(nse, 3), **dict(zip(["ddf", "alpha", "k_fast", "k_slow", "et", "gain"], np.round(par, 4)))})
        for i, run in enumerate(synthetic_runs(raw, par, area, N_RUNS)):
            name = f"{pt.point}__syn{i}"
            d = tmp / "rivers" / pt.river / "daily"
            d.mkdir(parents=True, exist_ok=True)
            run.to_csv(d / f"{name}.csv", index=False)
            B.DATA = tmp
            f, _ = B.build_point(pd.Series({**pt.to_dict(), "point": name}), g)
            f = f.reset_index().rename(columns={"index": "date"})
            f["origin_point"] = pt.point
            for c in static_cols:            # статика — как у реального поста
                f[c] = static.loc[pt.point, c]
            frames.append(f)
    B.DATA = ROOT / "data"
    syn = pd.concat(frames).dropna(subset=["lq_anom_lag30", "precip_60d"])
    syn["year"], syn["month"] = syn.date.dt.year, syn.date.dt.month
    # порог проходимости тем же правилом (5-й процентиль июль–сентябрь) по синтетическому ряду
    q_nav = syn[syn.month.isin([7, 8, 9])].groupby("point").q_m3s.quantile(0.05)
    syn["q_nav_m3s"] = syn.point.map(q_nav)
    syn["margin"] = syn.lq_spec - np.log(syn.q_nav_m3s * 86400 / (syn.catchment_area_km2 * 1e6) * 1000)
    syn = syn.sort_values(["point", "date"]).reset_index(drop=True)
    return syn, pd.DataFrame(report)


# ---------------- оценка ----------------
def dry_seasons(tr: pd.DataFrame, h: int) -> pd.DataFrame:
    s = tr[tr.month.isin([6, 7, 8, 9])].copy()
    for f in ["margin", "lq_anom", "lq_anom_ma7", "lq_anom_ma30", "lq_anom_lag7", "lq_anom_lag14", "lq_anom_lag30", "lq_spec"]:
        s[f] = s[f] - 0.4
    for f in ["precip_7d", "precip_30d", "precip_60d", "rain_30d"]:
        s[f] = s[f] * 0.6
    s["rec_margin"] = s.margin - s.recession_k_per_day * h
    s["y"] = (s.rec_margin < 0).astype(float)
    return s.sample(frac=0.3, random_state=0)


def evaluate(real: pd.DataFrame, syn: pd.DataFrame, h: int, mode: str) -> dict:
    d = M.add_target(real.copy(), h).dropna(subset=["y"] + M.FEATURES)
    ds = M.add_target(syn.copy(), h).dropna(subset=["y"] + M.FEATURES) if syn is not None else None
    parts = []
    for ty in M.VAL_YEARS:
        tr = M.train_slice(d, ty, h)
        te = d[(d.year == ty) & d.month.isin(M.DECISION_MONTHS)].copy()
        if mode == "dry":
            tr = pd.concat([tr, dry_seasons(tr, h)])
        if mode == "generator":
            tr = pd.concat([tr, ds])                # синтетика датирована 1997–2015 — всегда раньше теста
        if mode == "isotonic":
            fit_tr = tr[tr.year < ty - 3]
            cal = tr[(tr.year >= ty - 3) & tr.month.isin(M.DECISION_MONTHS)]
            m = M.fit(fit_tr)
            iso = IsotonicRegression(out_of_bounds="clip").fit(m.predict_proba(cal[M.FEATURES])[:, 1], cal.y)
            te["p"] = iso.predict(m.predict_proba(te[M.FEATURES])[:, 1])
        else:
            te["p"] = M.fit(tr).predict_proba(te[M.FEATURES])[:, 1]
        clim = d[(d.year < ty) & d.month.isin(M.DECISION_MONTHS)].groupby(["point", "month"]).y.mean()
        te["pc"] = [clim.get((p, mo), 0.1) for p, mo in zip(te.point, te.month)]
        parts.append(te)
    P = pd.concat(parts)
    y, p = P.y.to_numpy(), P.p.to_numpy()
    thr = M.best_threshold(y, p)
    sc = M.scores(y, p, thr)
    lowbin = P[P.p < 0.1]
    return {"h": h, "вариант": mode, "ROC_AUC": round(roc_auc_score(y, p), 3),
            "BSS": round(1 - np.mean((p - y) ** 2) / np.mean((P.pc - y) ** 2), 3),
            "CSI": round(sc["CSI"], 3), "REV_max": round(sc["REV_max"], 3),
            "калибровка_низ (прогноз/факт при p<0.1)": f"{lowbin.p.mean():.3f}/{lowbin.y.mean():.3f}"}


def main() -> None:
    real = M.load()
    syn, rep = build_synthetic_features()
    print("Калибровка гидрологической модели (NSE по логарифму расхода, 1998–2015):")
    print(rep.to_string(index=False))
    print(f"Синтетических строк: {len(syn)} ({syn.point.nunique()} прогонов)\n")
    rows = [evaluate(real, syn, h, mode) for h in (14, 30) for mode in ("real_only", "isotonic", "dry", "generator")]
    R = pd.DataFrame(rows)
    print(R.to_string(index=False))
    R.to_csv(M.OUT / "synthetic_augmentation.csv", index=False)
    rep.to_csv(M.OUT / "hydro_model_calibration.csv", index=False)


if __name__ == "__main__":
    main()
