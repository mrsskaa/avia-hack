"""Тест агрегатора против нынешней практики: «реакция по факту».

Нынешняя практика по ТЗ: срыв замечают по факту. Тревога поднимается, только когда окно уже закрыто:
расход ниже Q_nav сегодня ИЛИ лёд уже встал (по датам MODIS). Сравниваем на тех же днях, что и агрегатор
(experiment_aggregator.py → model/aggregator_predictions_h{14,30}.csv), годы 2012–2024, даты решения 15.08–31.10.

Порог агрегатора — тот же честный: для года Y подбирается только по годам до Y. Скрипт проверяет, что
POD/FAR/CSI агрегатора совпадают с model/aggregator_metrics.csv (±0,002 из-за округления прогнозов в CSV);
на слайдах для агрегатора — значения из aggregator_metrics.csv.

Выход: model/aggregator_vs_fact.csv (POD, FAR, CSI, REV_max, срок предупреждения по сезонам).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import ml_pipeline as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "model"
MAIN = ["tabaga", "kolymskoye", "tura"]
THR_W = {14: 0.23, 30: 0.17}
SIG_AGG = "агрегатор p_окно, честный порог по прошлым годам (2012–2024)"


def load(h: int) -> pd.DataFrame:
    qnav = json.loads((OUT / "risk_model.json").read_text(encoding="utf-8"))["q_nav_m3s"]
    d = pd.read_csv(ROOT / "data/final/daily_ml.csv", usecols=["date", "point", "q_m3s"], parse_dates=["date"])
    D = pd.read_csv(OUT / f"aggregator_predictions_h{h}.csv", parse_dates=["date"]).merge(d, on=["point", "date"], how="left")
    D["year"] = D.date.dt.year
    D["fact"] = ((D.q_m3s < D.point.map(qnav)) | (D.days_left <= 0)).astype(float)   # окно уже закрыто
    nested = []
    for ty in range(2012, 2025):                       # тот же честный порог, что в experiment_aggregator.py
        past, cur = D[D.year < ty], D[D.year == ty].copy()
        if cur.empty or past.y_any.nunique() < 2:
            continue
        cur["a_agg"] = (cur.p_comb >= M.best_threshold(past.y_any.to_numpy(), past.p_comb.to_numpy())).astype(float)
        nested.append(cur)
    N = pd.concat(nested)
    N["a_water"] = (N.p_w >= THR_W[h]).astype(float)
    return N


def leads(sub: pd.DataFrame, col: str) -> tuple[float, float, int]:
    """Срок от первой тревоги до первого дня, когда окно реально закрылось. Сезоны, где окно закрыто уже
    в первый день решения (15.08), исключены: там предупреждать нечего."""
    out = []
    for _, g in sub.sort_values("date").groupby(["point", "hy"]):
        closed = g[g.fact == 1]
        if closed.empty or closed.date.iloc[0] == g.date.iloc[0]:
            continue
        day = closed.date.iloc[0]
        alarms = g[(g[col] == 1) & (g.date <= day)]
        out.append((day - alarms.date.iloc[0]).days if not alarms.empty else 0)
    a = np.array(out, dtype=float)
    return float(np.median(a)), float(np.mean(a >= 7)), len(a)


def main() -> None:
    ref = pd.read_csv(OUT / "aggregator_metrics.csv")
    rows = []
    for h in (14, 30):
        N = load(h)
        for grp, sub in (("основные посты", N[N.point.isin(MAIN)]), ("все 7 постов", N)):
            y = sub.y_any.to_numpy()
            for name, col in (("сейчас: реакция по факту", "fact"), ("только вода", "a_water"), ("агрегатор вода + лёд", "a_agg")):
                sc = M.scores(y, sub[col].to_numpy(), 0.5, prob=False)
                med, share7, n = leads(sub, col)
                rows.append({"h": h, "посты": grp, "сигнал": name, "POD": round(sc["POD"], 3), "FAR": round(sc["FAR"], 3),
                             "CSI": round(sc["CSI"], 3), "REV_max": round(sc["REV_max"], 3),
                             "срок_предупр_медиана_сут": med, "доля_сезонов_за_7+_сут": round(share7, 2), "сезонов": n,
                             "дней": len(y), "доля_событий": round(y.mean(), 3)})
            r = ref[(ref.h == h) & (ref["посты"] == grp) & (ref["сигнал"] == SIG_AGG)].iloc[0]
            mine = rows[-1]
            # прогнозы в CSV сохранены с 4 значащими цифрами → у порога возможны расхождения в 3-м знаке
            assert all(abs(mine[k] - r[k]) <= 0.002 for k in ("POD", "FAR", "CSI")), (h, grp, mine, r.to_dict())
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "aggregator_vs_fact.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
