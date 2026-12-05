"""Какие новые признаки улучшают модель маловодья: проверка группами (абляция).

Все признаки причинные: на дату t используются только данные до t включительно.
Валидация та же, что в ml_pipeline.py: расширяющееся окно 2016–2025, даты решения июнь–август.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
import ml_pipeline as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def add_candidates(df: pd.DataFrame) -> pd.DataFrame:
    raw = []
    for p in sorted((ROOT / "data/rivers").glob("*/daily/*.csv")):
        r = pd.read_csv(p, encoding="utf-8-sig", parse_dates=["date"])[["date", "t2m_max_c", "gust_max_ms"]]
        r["point"] = p.stem
        raw.append(r)
    df = df.merge(pd.concat(raw), on=["point", "date"], how="left")
    g = df.groupby("point")
    season = df.date.dt.year
    since_apr = df.date >= pd.to_datetime(season.astype(str) + "-04-01")
    lq = df.lq_spec

    # A. Половодье этого года (насколько «полной» река вошла в лето)
    lq_s = lq.where(since_apr)
    df["peak_so_far"] = lq_s.groupby([df.point, season]).cummax()
    peak_norm = df[df.year <= M.TRAIN_END].groupby(["point", "year"]).lq_spec.max().groupby("point").mean()
    df["flood_peak_anom"] = df.peak_so_far - df.point.map(peak_norm)
    is_peak = lq_s.eq(df.peak_so_far)
    peak_day = df.date.where(is_peak).groupby([df.point, season]).ffill()
    df["days_since_peak"] = (df.date - peak_day).dt.days
    spec = np.exp(lq).where(since_apr, 0)
    df["flood_volume"] = spec.groupby([df.point, season]).cumsum()
    clim_vol = df[df.year <= M.TRAIN_END].groupby(["point", df.date.dt.dayofyear]).flood_volume.mean()
    df["flood_volume_anom"] = np.log((df.flood_volume + 1) / (pd.Series(list(zip(df.point, df.date.dt.dayofyear))).map(clim_vol).to_numpy() + 1))

    # B. Динамика ряда
    df["lq_min7_gap"] = lq - g.lq_spec.transform(lambda s: s.rolling(7).min())
    df["lq_std14"] = g.lq_spec.transform(lambda s: s.diff().rolling(14).std())
    df["lq_accel"] = df.lq_slope3 - df.lq_slope14

    # C. Нелинейности и взаимодействия (лекция: interaction features)
    df["margin_sq"] = df.margin ** 2
    df["margin_x_sin"] = df.margin * df.doy_sin
    df["margin_x_cos"] = df.margin * df.doy_cos
    df["doy_sin2"] = np.sin(4 * np.pi * df.date.dt.dayofyear / 365.25)
    df["doy_cos2"] = np.cos(4 * np.pi * df.date.dt.dayofyear / 365.25)

    # D. Погода: жара и сухие дни (испарение, отсутствие подпитки)
    df["tmax_ma14"] = g.t2m_max_c.transform(lambda s: s.rolling(14).mean())
    return df


def add_future_precip(df: pd.DataFrame, h: int) -> pd.DataFrame:
    """ПОТОЛОК, а не признак для продакшена: фактические осадки на (t, t+h] из ERA5.
    Имитирует идеальный метеопрогноз; показывает, сколько дал бы прогноз осадков."""
    raw = []
    for p in sorted((ROOT / "data/rivers").glob("*/daily/*.csv")):
        r = pd.read_csv(p, encoding="utf-8-sig", parse_dates=["date"])[["date", "precip_mm"]]
        r["point"] = p.stem
        r = r.sort_values("date")
        r[f"precip_next_{h}"] = r.precip_mm[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1)
        raw.append(r[["point", "date", f"precip_next_{h}"]])
    return df.merge(pd.concat(raw), on=["point", "date"], how="left")


GROUPS = {
    "A. Половодье этого года": ["flood_peak_anom", "days_since_peak", "flood_volume_anom"],
    "B. Динамика ряда": ["lq_min7_gap", "lq_std14", "lq_accel"],
    "C. Взаимодействия и 2-я гармоника": ["margin_sq", "margin_x_sin", "margin_x_cos", "doy_sin2", "doy_cos2"],
    "D. Жара (Tmax за 14 сут)": ["tmax_ma14"],
}


def evaluate(df: pd.DataFrame, h: int, feats: list[str]) -> dict:
    d = M.add_target(df.copy(), h).dropna(subset=["y"] + feats)
    parts = []
    for ty in M.VAL_YEARS:
        tr = M.train_slice(d, ty, h)
        te = d[(d.year == ty) & d.month.isin(M.DECISION_MONTHS)].copy()
        m = M.make_pipeline(M.StandardScaler(), M.LogisticRegression(C=M.C_REG, max_iter=3000)).fit(tr[feats], tr.y)
        te["p"] = m.predict_proba(te[feats])[:, 1]
        clim = tr[tr.month.isin(M.DECISION_MONTHS)].groupby(["point", "month"]).y.mean()
        te["pc"] = [clim.get((p, mo), tr.y.mean()) for p, mo in zip(te.point, te.month)]
        parts.append(te)
    P = pd.concat(parts)
    y, p = P.y.to_numpy(), P.p.to_numpy()
    thr = M.best_threshold(y, p)
    sc = M.scores(y, p, thr)
    return {"ROC_AUC": roc_auc_score(y, p), "BSS": 1 - np.mean((p - y) ** 2) / np.mean((P.pc - y) ** 2),
            "CSI": sc["CSI"], "REV_max": sc["REV_max"], "n": len(P)}


def main() -> None:
    df = add_candidates(M.load())
    all_new = sum(GROUPS.values(), [])
    # общий набор строк: где посчитаны все кандидаты, чтобы сравнение было на одних и тех же днях
    df = df.dropna(subset=all_new)
    rows = []
    for h in (14, 30):
        base = M.FEATURES
        b = evaluate(df, h, base)
        rows.append({"h": h, "набор": "Базовый (33 признака)", **b})
        for name, extra in GROUPS.items():
            rows.append({"h": h, "набор": f"+ {name}", **evaluate(df, h, base + extra)})
        rows.append({"h": h, "набор": "+ все новые группы", **evaluate(df, h, base + all_new)})
        dff = add_future_precip(df, h).dropna(subset=[f"precip_next_{h}"])
        rows.append({"h": h, "набор": "ПОТОЛОК: + идеальный прогноз осадков", **evaluate(dff, h, base + GROUPS["C. Взаимодействия и 2-я гармоника"] + [f"precip_next_{h}"])})
    R = pd.DataFrame(rows)
    for c in ("ROC_AUC", "BSS", "CSI", "REV_max"):
        R[c] = R[c].round(3)
    print(R.to_string(index=False))
    R.to_csv(M.OUT / "feature_ablation.csv", index=False)


if __name__ == "__main__":
    main()
