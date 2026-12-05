"""Даты ледостава и вскрытия MODIS (Qiu et al., 2026, Zenodo 10.5281/zenodo.17054619) в точках наших постов.

Вход: raw/modis_ice/<River>_freezeup_DOHY.zip и <River>_breakup_DOHY.zip (River = Lena, Kolyma, Yenisey).
Выход: data/ice/modis_ice_dates.csv — пост, гидрологический год, дата ледостава, дата вскрытия.

DOHY — день гидрологического года, 1 = 1 октября. Проекция EPSG:3995 (полярная стереографическая,
широта истинного масштаба 71° с. ш., центральный меридиан 0°) — пересчёт координат реализован здесь же.
Для каждого поста берётся медиана значений в окне ±RADIUS пикселей вокруг точки (река уже маски нет).
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import tifffile

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw/modis_ice"
OUT = ROOT / "data/ice"
RADIUS = 3

A, E = 6378137.0, 0.0818191908426
LAT_TS = np.deg2rad(71.0)

POINTS = {  # пост: (река в наборе MODIS, широта, долгота)
    "tabaga": ("Lena", 61.83, 129.60), "kusur": ("Lena", 70.68, 127.39),
    "okhotsky_perevoz": ("Lena", 61.87, 135.50), "verkhoyansky_perevoz": ("Lena", 63.32, 132.02),
    "suntar": ("Lena", 62.15, 117.65), "khatyrik_khomo": ("Lena", 63.95, 124.83),
    "kolymskoye": ("Kolyma", 68.73, 158.72), "srednekolymsk": ("Kolyma", 67.47, 153.69),
    "tura": ("Yenisey", 64.27, 100.27),
}


def to_polar(lat: float, lon: float) -> tuple[float, float]:
    phi, lam = np.deg2rad(lat), np.deg2rad(lon)

    def t(p):
        return np.tan(np.pi / 4 - p / 2) / ((1 - E * np.sin(p)) / (1 + E * np.sin(p))) ** (E / 2)

    mc = np.cos(LAT_TS) / np.sqrt(1 - E ** 2 * np.sin(LAT_TS) ** 2)
    rho = A * mc * t(phi) / t(LAT_TS)
    return rho * np.sin(lam), -rho * np.cos(lam)


def read_tif(data: bytes):
    with tifffile.TiffFile(io.BytesIO(data)) as tf:
        page = tf.pages[0]
        arr = page.asarray().astype(float)
        scale = page.tags["ModelPixelScaleTag"].value
        tie = page.tags["ModelTiepointTag"].value
        nod = page.tags.get("GDAL_NODATA")
    if nod is not None:
        try:
            arr[arr == float(nod.value)] = np.nan
        except ValueError:
            pass
    x0, y0 = tie[3], tie[4]
    return arr, x0, y0, scale[0], scale[1]


def sample(arr, x0, y0, sx, sy, x, y):
    col, row = int((x - x0) / sx), int((y0 - y) / sy)
    if not (0 <= row < arr.shape[0] and 0 <= col < arr.shape[1]):
        return np.nan, 0
    win = arr[max(row - RADIUS, 0): row + RADIUS + 1, max(col - RADIUS, 0): col + RADIUS + 1]
    vals = win[np.isfinite(win) & (win > 0) & (win < 366)]
    return (float(np.median(vals)), int(vals.size)) if vals.size else (np.nan, 0)


def main() -> None:
    rows = []
    for kind in ("freezeup", "breakup"):
        for river in ("Lena", "Kolyma", "Yenisey"):
            zpath = RAW / f"{river}_{kind}_DOHY.zip"
            if not zpath.exists():
                print(f"нет файла {zpath.name}")
                continue
            with zipfile.ZipFile(zpath) as z:
                for name in sorted(z.namelist()):
                    m = re.search(r"(\d{4})\.tif$", name)
                    if not m:
                        continue
                    hy = int(m.group(1))
                    arr, x0, y0, sx, sy = read_tif(z.read(name))
                    for pt, (rv, lat, lon) in POINTS.items():
                        if rv != river:
                            continue
                        x, y = to_polar(lat, lon)
                        v, npx = sample(arr, x0, y0, sx, sy, x, y)
                        rows.append({"point": pt, "hy": hy, "kind": kind, "dohy": v, "pixels": npx})
    df = pd.DataFrame(rows)
    wide = df.pivot_table(index=["point", "hy"], columns="kind", values="dohy").reset_index()
    for k in ("freezeup", "breakup"):
        if k in wide:
            wide[f"{k}_date"] = pd.to_datetime(wide.hy.astype(int) - 1, format="%Y") + pd.offsets.DateOffset(months=9) \
                + pd.to_timedelta(wide[k] - 1, unit="D")
    OUT.mkdir(parents=True, exist_ok=True)
    wide.to_csv(OUT / "modis_ice_dates.csv", index=False)
    print(wide.groupby("point")[[c for c in ("freezeup", "breakup") if c in wide]].agg(["count", "mean", "std"]).round(1).to_string())


if __name__ == "__main__":
    main()
