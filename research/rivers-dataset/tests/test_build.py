"""Проверка логики скрипта без интернета: сеть подменяется ответами в формате Open-Meteo / R-ArcticNET.
Значения в ответах — тестовые заглушки, в датасет они не попадают (пишется во временную папку)."""
import datetime as dt
import json
import math
import pathlib
import sys
import tempfile
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import build_rivers_dataset as b  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ARCH = json.loads((HERE / "sample_archive.json").read_text())
FLOOD = json.loads((HERE / "sample_flood_multi.json").read_text())
calls = []


def days(a, z):
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(z)
    return [(d0 + dt.timedelta(i)).isoformat() for i in range((d1 - d0).days + 1)]


def fake_get(url):
    calls.append(url)
    u = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(u.query)
    if "r-arcticnet" in url:
        hdr = "PointID\tCode\tYear\tJan\tFeb\tMar\tApr\tMay\tJun\tJul\tAug\tSep\tOct\tNov\tDec\tAnnual\n"
        rows = "".join(f"6352\t3861\t{y}\t1\t1\t1\t1\t300\t5000\t2500\t2400\t1500\t200\t40\t8\t0\n" for y in (1997, 1998, 1999))
        rows += "7264\t49001\t1925.000\t\t\t\t\t\t\t\t25.300\t22.700\t20.600\t18.200\t17.100\t\n"  # формат из Barents_Sea
        return (hdr + rows).encode()
    t = days(q["start_date"][0], q["end_date"][0])
    if "archive-api" in url:
        out = {"latitude": float(q["latitude"][0]), "longitude": float(q["longitude"][0]), "daily": {"time": t}}
        for v in q["daily"][0].split(","):
            col = ARCH["daily"].get(v, [0])
            vals = []
            for d in t:
                doy = dt.date.fromisoformat(d).timetuple().tm_yday
                if v.startswith("temperature"):
                    vals.append(round(-25 * math.cos(2 * math.pi * (doy - 15) / 365), 1))
                elif v == "snow_depth_max":
                    vals.append(0.4 if doy < 140 or doy > 290 else 0.0)
                elif v == "wind_direction_10m_dominant":
                    vals.append((doy * 7) % 360)
                elif v.startswith("wind"):
                    vals.append(12 if doy % 10 == 0 else 5)
                else:
                    vals.append(1.0 if doy % 3 == 0 else 0)
            out["daily"][v] = vals
        return json.dumps(out).encode()
    if "flood-api" in url:
        lats, lons = q["latitude"][0].split(","), q["longitude"][0].split(",")
        res = []
        for i, (la, lo) in enumerate(zip(lats, lons)):
            scale = 2500 if i == len(lats) // 2 else 50   # центральная ячейка «на русле»
            vals = []
            for d in t:
                doy = dt.date.fromisoformat(d).timetuple().tm_yday
                vals.append(round(scale * max(0.01, math.sin(math.pi * (doy - 130) / 200)) if 130 < doy < 330 else 0.1, 2))
            res.append({"latitude": float(la), "longitude": float(lo), "daily": {"time": t, "river_discharge": vals}})
        return json.dumps(res if len(res) > 1 else res[0]).encode()
    raise AssertionError(url)


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    b.RAW, b.OUT = tmp / "raw", tmp / "data"
    b.RAW.mkdir(parents=True)
    b.http_get = fake_get
    b.time.sleep = lambda s: None
    obs = b.load_rarctic()
    assert obs["6352"][(1998, 6)] == 5000
    assert obs["7264"][(1925, 8)] == 25.3
    pts = [p for p in b.POINTS if p[0] == "yana"]
    b.build(pts, "1997-01-01", "2000-12-31", obs)
    rd = b.OUT / "rivers" / "yana"
    import csv
    pts_csv = list(csv.DictReader(open(rd / "points.csv", encoding="utf-8-sig")))
    assert len(pts_csv) == 3, pts_csv
    ub = [r for r in pts_csv if r["point"] == "ubileinaya"][0]
    assert ub["glofas_lat"] and abs(float(ub["glofas_lat"]) - 70.77) < 0.01, ub   # выбрана центральная ячейка
    bar = [r for r in pts_csv if r["point"] == "yana_bar"][0]
    assert bar["glofas_lat"] == "", bar                                          # для бара расход не берём
    daily = list(csv.DictReader(open(rd / "daily" / "ubileinaya.csv", encoding="utf-8-sig")))
    assert len(daily) == 1461 and daily[0]["date"] == "1997-01-01" and daily[0]["discharge_m3s"] != ""
    yearly = list(csv.DictReader(open(rd / "yearly_features.csv", encoding="utf-8-sig")))
    y98 = [r for r in yearly if r["point"] == "ubileinaya" and r["year"] == "1998"][0]
    for k in ["snowfall_oct_apr_cm", "snow_depth_max_winter_m", "spring_thaw_doy", "autumn_freeze_doy",
              "precip_jun_sep_mm", "days_wind_ge10_jul_sep", "q_mean_aug", "q_aug_vs_norm", "low_water_days_jul_sep"]:
        assert y98[k] != "", (k, y98)
    y97 = [r for r in yearly if r["point"] == "ubileinaya" and r["year"] == "1997"][0]
    assert y97["snowfall_oct_apr_cm"] == "", "зима 1996/97 неполная — должно быть пусто"
    val = list(csv.DictReader(open(rd / "glofas_vs_observed.csv", encoding="utf-8-sig")))
    assert val and all(r["point"] == "ubileinaya" for r in val)
    assert (b.OUT / "all_rivers_yearly.csv").exists()
    # повторный запуск берёт всё из кэша
    n = len(calls)
    b.OFFLINE = True
    b.build(pts, "1997-01-01", "2000-12-31", obs, fetch=False)
    assert len(calls) == n, "повторная сборка не должна ходить в сеть"
    print("OK: точек", len(pts_csv), "| суточных строк", len(daily), "| признаков в году", len(y98), "| запросов", n)
    print({k: y98[k] for k in ["spring_thaw_doy", "autumn_freeze_doy", "warm_season_days", "q_mean_aug", "q_aug_vs_norm", "strong_wind_days_N"]})


if __name__ == "__main__":
    main()
