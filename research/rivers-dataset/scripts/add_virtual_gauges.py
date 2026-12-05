"""Добавляет виртуальные гидропосты в датасет.

Виртуальный гидропост — ячейка GloFAS v4 на реке в точке реального поста R-ArcticNET.
Ячейка выбрана так же, как в build_rivers_dataset.py: из сетки ±0,1° берётся ячейка,
чей средний расход за июнь–август 1998 ближе всего к наблюдённому на посту.
Погода — ERA5 (Open-Meteo archive) в координатах поста, те же 10 переменных.
Данные скачаны через браузер (у среды сборки нет интернета) в raw/virtual_gauges_1997_2026.csv.

Запуск:  python scripts/add_virtual_gauges.py raw/virtual_gauges_1997_2026.csv [ещё csv ...]
Затем:   python scripts/build_final_dataset.py && python scripts/ml_pipeline.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# river, river_ru, point, name_ru, lat, lon, rarctic_id, obs_q, glofas_lat, glofas_lon, glofas_jja_1998, obs_jja_1998
VIRTUAL = [
    ("lena", "Лена", "ust_kut", "Усть-Кут", 56.77, 105.65, "6141", 355, 56.675, 105.775, 637.4, 563.8),
    ("lena", "Лена", "kusur", "Кюсюр", 70.68, 127.39, "6342", 16761, 70.775, 127.475, 53579.5, 54033.3),
    ("kolyma", "Колыма", "srednekolymsk", "Среднеколымск", 67.47, 153.69, "5951", 2237, 67.375, 153.575, 5881.3, 5803.3),
    ("aldan", "Алдан", "okhotsky_perevoz", "Охотский Перевоз (у Хандыги)", 61.87, 135.50, "6235", 4245, 61.775, 135.425, 10040.7, 9052.7),
    ("aldan", "Алдан", "verkhoyansky_perevoz", "Верхоянский Перевоз", 63.32, 132.02, "6236", 5246, 63.275, 132.125, 13004.7, 12640.0),
    ("vilyuy", "Вилюй", "suntar", "Сунтар", 62.15, 117.65, "6265", 788, 62.125, 117.625, 3578.7, 2523.3),
    ("vilyuy", "Вилюй", "khatyrik_khomo", "Хатырык-Хомо", 63.95, 124.83, "6266", 1480, 63.975, 124.725, 6651.7, 3766.8),
    ("n_tunguska", "Нижняя Тунгуска", "bolshoy_porog", "Большой Порог", 65.63, 90.02, "6626", 3490, 65.625, 89.975, 12622.5, 12716.7),
]
# площадь водосбора — R-ArcticNET (страницы Points/P<id>.html); длина и площадь бассейна реки — справочно;
# высота — Open-Meteo elevation API (DEM), у исходных постов — высота ячейки ERA5 (небольшое расхождение источников)
GEO = {
    "ust_kut": (71400, 4400, 2490000, 377), "kusur": (2430000, 4400, 2490000, 71),
    "srednekolymsk": (361000, 2129, 643000, 16), "okhotsky_perevoz": (514000, 2273, 702000, 138),
    "verkhoyansky_perevoz": (696000, 2273, 702000, 90), "suntar": (202000, 2650, 454000, 113),
    "khatyrik_khomo": (452000, 2650, 454000, 74), "bolshoy_porog": (447000, 2989, 473000, 43),
}
NOTE = {"suntar": "Вилюй зарегулирован Вилюйской ГЭС; GloFAS завышает расход в 1,4 раза",
        "khatyrik_khomo": "Вилюй зарегулирован Вилюйской ГЭС; GloFAS завышает расход в 1,8 раза"}
DAILY_COLS = ["date", "t2m_mean_c", "t2m_min_c", "t2m_max_c", "precip_mm", "rain_mm", "snowfall_cm",
              "snow_depth_max_m", "wind_max_ms", "gust_max_ms", "wind_dir_deg", "discharge_m3s"]


def main(paths: list[str]) -> None:
    raw = pd.concat([pd.read_csv(p) for p in paths]).drop_duplicates(["point", "date"])
    geo = pd.read_csv(ROOT / "data/static/geography.csv")
    geo = geo[~geo.point.isin(GEO)]
    new_geo = []
    for river, river_ru, pid, name, lat, lon, rid, obs_q, glat, glon, gjja, ojja in VIRTUAL:
        d = raw[raw.point == pid].sort_values("date")
        if d.empty:
            print(f"нет данных: {pid}")
            continue
        rdir = ROOT / "data/rivers" / river
        (rdir / "daily").mkdir(parents=True, exist_ok=True)
        d[DAILY_COLS].to_csv(rdir / "daily" / f"{pid}.csv", index=False, encoding="utf-8-sig")
        q = d.set_index(pd.to_datetime(d.date)).discharge_m3s.astype(float)
        summer = q[q.index.month.isin([7, 8, 9])]
        row = {"river": river, "river_ru": river_ru, "point": pid, "name_ru": name, "lat": lat, "lon": lon,
               "kind": "gauge", "rarctic_id": rid, "obs_q": obs_q, "era5_lat": lat, "era5_lon": lon,
               "glofas_lat": glat, "glofas_lon": glon, "glofas_mean_jja_1998": gjja, "obs_ref_jja": ojja,
               "snap_method": "наблюдения июнь–август 1998 (виртуальный пост)", "days": len(d),
               "first_date": d.date.iloc[0], "last_date": d.date.iloc[-1],
               "q_p20_jul_sep": round(summer.quantile(0.2), 1), "q_median_aug": round(q[q.index.month == 8].median(), 1)}
        pfile = rdir / "points.csv"
        pts = pd.read_csv(pfile, encoding="utf-8-sig") if pfile.exists() else pd.DataFrame(columns=list(row))
        pts = pd.concat([pts[pts.point != pid], pd.DataFrame([row])], ignore_index=True)
        pts.to_csv(pfile, index=False, encoding="utf-8-sig")
        area, length, basin, elev = GEO[pid]
        new_geo.append({"river": river, "point": pid, "catchment_area_km2": area, "river_length_km": length,
                        "basin_area_km2": basin, "gauge_elev_m": elev, "permafrost": "сплошная" if lat > 60 else "островная",
                        "source_area": f"R-ArcticNET P{rid}", "source_length_basin": "справочно (Wikipedia/БРЭ)",
                        "note": "виртуальный пост GloFAS. " + NOTE.get(pid, "")})
        print(f"{pid}: {len(d)} суток, GloFAS/наблюдения июнь–август 1998 = {gjja / ojja:.2f}")
    pd.concat([geo, pd.DataFrame(new_geo)], ignore_index=True).to_csv(ROOT / "data/static/geography.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1:])
