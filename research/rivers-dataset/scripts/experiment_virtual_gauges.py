"""Дают ли виртуальные гидропосты прирост качества модели маловодья.

Варианты обучения (модель та же — логистическая регрессия, признаки те же):
  A. 6 исходных постов (текущая модель)
  B. 6 + 4 виртуальных без Вилюя (Кюсюр, Среднеколымск, Охотский и Верхоянский Перевозы)
  C. 6 + 6 виртуальных, включая Вилюй (GloFAS завышает расход в 1,4–1,8 раза: водохранилище ГЭС)

Оценка — ТОЛЬКО на 6 исходных постах, годы 2016–2025 (расширяющееся окно), даты решения июнь–август:
так варианты сравниваются на одних и тех же днях.
Дополнительно: перенос на новые реки — модель A (без новых постов) против моделей с ними на виртуальных постах.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
import ml_pipeline as M  # noqa: E402

ORIG = ["dzhangky", "ubileinaya", "vorontsovo", "kolymskoye", "tabaga", "tura"]
VIRT_NO_VILYUY = ["kusur", "srednekolymsk", "okhotsky_perevoz", "verkhoyansky_perevoz"]
VILYUY = ["suntar", "khatyrik_khomo"]
VARIANTS = {"A. 6 исходных": ORIG, "B. + 4 виртуальных без Вилюя": ORIG + VIRT_NO_VILYUY,
            "C. + 6 виртуальных с Вилюем": ORIG + VIRT_NO_VILYUY + VILYUY}


def metrics(P: pd.DataFrame, thr: float | None = None) -> dict:
    y, p = P.y.to_numpy(), P.p.to_numpy()
    t = thr if thr is not None else M.best_threshold(y, p)
    sc = M.scores(y, p, t)
    return {"ROC_AUC": roc_auc_score(y, p), "BSS": 1 - np.mean((p - y) ** 2) / np.mean((P.pc - y) ** 2),
            "CSI": sc["CSI"], "POD": sc["POD"], "FAR": sc["FAR"], "REV_max": sc["REV_max"], "порог": t,
            "событий_дней": int(y.sum())}


def run(base: pd.DataFrame, h: int):
    d = M.add_target(base.copy(), h).dropna(subset=["y"] + M.FEATURES)
    out = {}
    for name, pts in VARIANTS.items():
        dv = d[d.point.isin(pts)]
        parts = []
        for ty in M.VAL_YEARS:
            tr = M.train_slice(dv, ty, h)
            te = d[(d.year == ty) & d.month.isin(M.DECISION_MONTHS)].copy()   # все 12 постов, фильтруем ниже
            te["p"] = M.fit(tr).predict_proba(te[M.FEATURES])[:, 1]
            clim = d[(d.year < ty) & d.month.isin(M.DECISION_MONTHS)].groupby(["point", "month"]).y.mean()
            te["pc"] = [clim.get((p, mo), 0.1) for p, mo in zip(te.point, te.month)]
            te["variant"] = name
            parts.append(te)
        out[name] = pd.concat(parts)
    return d, out


def main() -> None:
    base = M.load()
    rows, per_point, transfer = [], [], []
    for h in (14, 30):
        d, out = run(base, h)
        thr_ref = None
        for name, P in out.items():
            Po = P[P.point.isin(ORIG)]
            m = metrics(Po)
            rows.append({"h": h, "вариант": name, "обучающих_строк": int(d[d.point.isin(VARIANTS[name])].shape[0]),
                         **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()}})
            for pt, g in Po.groupby("point"):
                if g.y.nunique() > 1:
                    per_point.append({"h": h, "вариант": name, "пост": pt, "ROC_AUC": round(roc_auc_score(g.y, g.p), 3),
                                      "Brier": round(float(np.mean((g.p - g.y) ** 2)), 4)})
            # перенос: качество на виртуальных постах (для A они новые реки, для B/C — нет)
            Pv = P[P.point.isin(VIRT_NO_VILYUY + VILYUY)]
            if Pv.y.nunique() > 1:
                mv = metrics(Pv)
                transfer.append({"h": h, "вариант": name, **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in mv.items()}})
    R = pd.DataFrame(rows)
    print("Оценка на 6 исходных постах, 2016–2025:")
    print(R.to_string(index=False))
    print("\nПо постам (ROC AUC / Brier):")
    pp = pd.DataFrame(per_point)
    print(pp.pivot_table(index=["h", "пост"], columns="вариант", values="Brier").round(4).to_string())
    print("\nНа виртуальных постах (для варианта A — реки, которых модель не видела):")
    print(pd.DataFrame(transfer).to_string(index=False))
    R.to_csv(M.OUT / "virtual_gauges_eval.csv", index=False)
    pp.to_csv(M.OUT / "virtual_gauges_per_point.csv", index=False)
    pd.DataFrame(transfer).to_csv(M.OUT / "virtual_gauges_transfer.csv", index=False)


if __name__ == "__main__":
    main()
