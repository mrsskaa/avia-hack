"""Дискретная модель выживаемости против текущей логистической регрессии.

Модель выживаемости (landmark discrete-time hazard): для дня решения t и шага k = 1..30
оценивается суточный риск h_k = P(первое падение ниже Q_nav на день t+k | его не было на (t, t+k-1], x_t).
Обучение — логистическая регрессия на «днях под риском» (person-period), признаки x_t плюс k.
Вероятность события за горизонт: P(T <= h) = 1 - prod_{k<=h} (1 - h_k).
Выход — вся кривая вероятности закрытия окна по дням, а не две точки.

Сравнение с текущей моделью (две отдельные логрегрессии на 14 и 30 суток) — та же валидация
расширяющимся окном 2016–2025, даты решения июнь–август, те же метрики + C-index по времени до события.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
import ml_pipeline as M  # noqa: E402

KMAX = 30
BASE_F = [f for f in M.FEATURES if f != "rec_margin"]


def first_passage(df: pd.DataFrame) -> pd.Series:
    """Число суток до первого дня ниже Q_nav после t (1..KMAX), NaN — не случилось в пределах KMAX; -1 — нет данных."""
    out = np.full(len(df), np.nan)
    for _, idx in df.groupby("point").indices.items():
        q = df.q_m3s.to_numpy()[idx]
        nav = df.q_nav_m3s.to_numpy()[idx]
        below = q < nav
        n = len(idx)
        for j in range(n):
            if j + KMAX >= n:
                out[idx[j]] = -1  # конец ряда — цензура, исключаем
                continue
            w = below[j + 1: j + 1 + KMAX]
            hit = np.argmax(w) if w.any() else -1
            out[idx[j]] = hit + 1 if hit >= 0 else np.nan
    return pd.Series(out, index=df.index)


def person_period(d: pd.DataFrame, step: int = 2) -> pd.DataFrame:
    """Разворачиваем дни решения в строки (t, k) под риском."""
    d = d.iloc[::step]
    rows = []
    T = d["T"].to_numpy()
    X = d[BASE_F]
    for k in range(1, KMAX + 1):
        at_risk = np.isnan(T) | (T >= k)
        sub = X[at_risk].copy()
        sub["k"] = k
        sub["log_k"] = np.log(k)
        sub["rec_margin_k"] = sub.margin - sub.recession_k_per_day * k
        sub["y"] = (T[at_risk] == k).astype(int)
        rows.append(sub)
    return pd.concat(rows, ignore_index=True)


SURV_F = BASE_F + ["k", "log_k", "rec_margin_k"]


def survival_curve(model, d: pd.DataFrame) -> np.ndarray:
    """Матрица n × KMAX: P(T <= k)."""
    X = d[BASE_F]
    S = np.ones(len(d))
    cum = np.zeros((len(d), KMAX))
    for k in range(1, KMAX + 1):
        Xk = X.copy()
        Xk["k"], Xk["log_k"] = k, np.log(k)
        Xk["rec_margin_k"] = Xk.margin - Xk.recession_k_per_day * k
        hk = model.predict_proba(Xk[SURV_F])[:, 1]
        S = S * (1 - hk)
        cum[:, k - 1] = 1 - S
    return cum


def c_index(T: np.ndarray, risk: np.ndarray) -> float:
    """Harrell's C: у кого событие раньше, у того риск должен быть выше. NaN в T — цензура на KMAX."""
    t = np.where(np.isnan(T), KMAX + 1, T)
    ev = ~np.isnan(T)
    rng = np.random.default_rng(0)
    idx = rng.choice(len(t), size=min(len(t), 4000), replace=False)
    t, ev, r = t[idx], ev[idx], risk[idx]
    conc = tot = 0.0
    for i in np.where(ev)[0]:
        m = t > t[i]
        tot += m.sum()
        conc += (r[i] > r[m]).sum() + 0.5 * (r[i] == r[m]).sum()
    return conc / tot


def main() -> None:
    base = M.load()
    base["T"] = first_passage(base)
    base = base[base["T"] != -1]
    results, preds = [], []
    for ty in M.VAL_YEARS:
        tr_all = base[(base.year < ty) & (base.date + pd.Timedelta(days=KMAX + 1) < pd.Timestamp(ty, 1, 1))].dropna(subset=BASE_F)
        te = base[(base.year == ty) & base.month.isin(M.DECISION_MONTHS)].dropna(subset=BASE_F).copy()
        pp = person_period(tr_all)
        surv = make_pipeline(StandardScaler(), LogisticRegression(C=M.C_REG, max_iter=3000)).fit(pp[SURV_F], pp.y)
        cum = survival_curve(surv, te)
        te["s14"], te["s30"] = cum[:, 13], cum[:, 29]
        for h in (14, 30):
            d = M.add_target(base.copy(), h).dropna(subset=["y"] + M.FEATURES)
            tr = M.train_slice(d, ty, h)
            m = M.fit(tr)
            dd = d.loc[d.index.intersection(te.index)]
            te.loc[dd.index, f"l{h}"] = m.predict_proba(dd[M.FEATURES])[:, 1]
            te.loc[dd.index, f"y{h}"] = dd.y
        preds.append(te)
    P = pd.concat(preds).dropna(subset=["l14", "l30", "y14", "y30"])
    T = P["T"].to_numpy()
    for h in (14, 30):
        y = P[f"y{h}"].to_numpy()
        for name, col in (("Логистическая регрессия", f"l{h}"), ("Модель выживаемости", f"s{h}")):
            p = P[col].to_numpy()
            thr = M.best_threshold(y, p)
            sc = M.scores(y, p, thr)
            results.append({"h": h, "model": name, "ROC_AUC": round(sc["ROC_AUC"], 3), "CSI": round(sc["CSI"], 3),
                            "POD": round(sc["POD"], 3), "FAR": round(sc["FAR"], 3), "REV_max": round(sc["REV_max"], 3),
                            "Brier": round(float(np.mean((p - y) ** 2)), 4), "threshold": thr})
        # физическая модель: экстраполяция спада ln Q_{t+h} = ln Q_t - k*h, тревога если запас к концу горизонта < 0
        score = -(P.margin - P.recession_k_per_day * h).to_numpy()
        warn = (score > 0).astype(float)
        sc = M.scores(y, warn, 0.5, prob=False)
        results.append({"h": h, "model": "Физическая модель (спад)", "ROC_AUC": round(roc_auc_score(y, score), 3),
                        "CSI": round(sc["CSI"], 3), "POD": round(sc["POD"], 3), "FAR": round(sc["FAR"], 3),
                        "REV_max": round(sc["REV_max"], 3), "Brier": None, "threshold": "запас < 0"})
    R = pd.DataFrame(results)
    print(R.to_string(index=False))
    print(f"\nC-index (время до события, риск = p30): логрегрессия {c_index(T, P.l30.to_numpy()):.3f}, "
          f"выживаемость {c_index(T, P.s30.to_numpy()):.3f}, "
          f"физика {c_index(T, -(P.margin - P.recession_k_per_day * 30).to_numpy()):.3f}")
    print(f"Несогласованность p30 < p14: логрегрессия {(P.l30 < P.l14).mean():.1%}, выживаемость {(P.s30 < P.s14).mean():.1%}")
    R.to_csv(M.OUT / "survival_vs_logit.csv", index=False)

    # Тура 2026: модель выживаемости, обученная до 2025, — кривая даты закрытия окна
    tr_all = base[base.date < "2025-10-30"].dropna(subset=BASE_F)
    surv = make_pipeline(StandardScaler(), LogisticRegression(C=M.C_REG, max_iter=3000)).fit(*(lambda pp: (pp[SURV_F], pp.y))(person_period(tr_all)))
    tu = base[(base.point == "tura") & (base.date >= "2026-06-09") & (base.date <= "2026-07-27")].dropna(subset=BASE_F).copy()
    cum = survival_curve(surv, tu)
    tu["s14"], tu["s30"] = cum[:, 13], cum[:, 29]
    thr14 = R[(R.h == 14) & (R.model == "Модель выживаемости")].threshold.iloc[0]
    thr30 = R[(R.h == 30) & (R.model == "Модель выживаемости")].threshold.iloc[0]
    a = tu.date[tu.s14 >= thr14]; w = tu.date[tu.s30 >= thr30]
    for h in (14, 30):
        ph = tu.date[(tu.margin - tu.recession_k_per_day * h) < 0]
        print(f"Тура 2026 (физика, {h} сут): первый сигнал {ph.iloc[0].date() if len(ph) else None}")
    print(f"\nТура 2026 (выживаемость): «внимание» {w.iloc[0].date() if len(w) else None}, «тревога» {a.iloc[0].date() if len(a) else None}")
    for day in ("2026-06-29", "2026-07-02", "2026-07-10"):
        i = np.where(tu.date == pd.Timestamp(day))[0][0]
        c = cum[i]
        med = int(np.argmax(c >= 0.5)) + 1 if (c >= 0.5).any() else None
        print(f"  на {day}: P(окно закроется ≤7 сут)={c[6]:.2f}, ≤14={c[13]:.2f}, ≤30={c[29]:.2f}; медиана даты закрытия: "
              f"{(pd.Timestamp(day) + pd.Timedelta(days=med)).date() if med else 'позже 30 сут'}")


if __name__ == "__main__":
    main()
