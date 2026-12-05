"""Датасет по 8 северным рекам: погода ERA5 и расход воды GloFAS (Open-Meteo) + наблюдения R-ArcticNET.

Запуск (Python 3.9+, только стандартная библиотека, нужен интернет):
    python build_rivers_dataset.py                 # всё целиком
    python build_rivers_dataset.py --part 1/3      # треть рек (для запуска на нескольких компьютерах)
    python build_rivers_dataset.py --only-build    # собрать таблицы из папки raw/ (например, после того как
                                                   # сложили в неё raw/ со всех компьютеров) — без интернета

Что получается в ../data/:
    rivers/<река>/points.csv                 точки: координаты, выбранная ячейка GloFAS, проверка по наблюдениям
    rivers/<река>/daily/<точка>.csv           суточные ряды 1997 — сейчас: погода + расход
    rivers/<река>/yearly_features.csv         признаки по годам и точкам (снег, осадки, ветер, температура, расход)
    rivers/<река>/observed_monthly.csv        наблюдённые месячные расходы R-ArcticNET (до ~2000 г.)
    rivers/<река>/glofas_vs_observed.csv      сверка GloFAS с наблюдениями в общие месяцы
    rivers/<река>/outcomes.csv                итоги навигаций по годам из источников (копия строк outcomes_by_year.csv)
    all_rivers_yearly.csv                     все годовые признаки в одной таблице

Ограничения бесплатного Open-Meteo: 5 000 «вызовов» в час и 10 000 в сутки, где ряд в 30 лет по одной точке
весит около 780 вызовов. Скрипт сам ждёт при превышении лимита и продолжает с места остановки (кэш в ../raw/).
Весь набор весит ~30 тыс. вызовов: на одном компьютере это ~3 суток, на трёх (--part 1/3, 2/3, 3/3) — около суток.
"""
import argparse
import csv
import datetime as dt
import json
import math
import pathlib
import ssl
import statistics as st
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
OUT = ROOT / "data"

# Точки: посты R-ArcticNET (координаты и средний наблюдённый расход за все годы — для выбора ячейки GloFAS)
# и маршрутные точки. obs_q — среднегодовой наблюдённый расход, м³/с (R-ArcticNET, полные годы).
POINTS = [
    # river, river_ru, point, name_ru, lat, lon, kind, rarctic_id, obs_q
    ("lena", "Лена", "ust_kut", "Усть-Кут", 56.77, 105.65, "gauge", "6141", 355),
    ("lena", "Лена", "tabaga", "Табага (Якутск)", 61.83, 129.60, "gauge", "6147", 7007),
    ("lena", "Лена", "kusur", "Кюсюр", 70.68, 127.39, "gauge", "6342", 16761),
    ("yana", "Яна", "dzhangky", "Джангкы (Усть-Куйга)", 69.77, 135.23, "gauge", "6351", 925),
    ("yana", "Яна", "ubileinaya", "Юбилейная", 70.77, 136.08, "gauge", "6352", 1021),
    ("yana", "Яна", "yana_bar", "Бар Яны", 71.60, 136.70, "weather", "", None),
    ("indigirka", "Индигирка", "vorontsovo", "Воронцово", 69.57, 147.53, "gauge", "6353", 1590),
    ("indigirka", "Индигирка", "chokurdakh", "Чокурдах", 70.62, 147.90, "route", "", None),
    ("kolyma", "Колыма", "srednekolymsk", "Среднеколымск", 67.47, 153.69, "gauge", "5951", 2237),
    ("kolyma", "Колыма", "kolymskoye", "Колымское", 68.73, 158.72, "gauge", "5952", 3254),
    ("aldan", "Алдан", "okhotsky_perevoz", "Охотский Перевоз (у Хандыги)", 61.87, 135.50, "gauge", "6235", 4245),
    ("aldan", "Алдан", "verkhoyansky_perevoz", "Верхоянский Перевоз", 63.32, 132.02, "gauge", "6236", 5246),
    ("vilyuy", "Вилюй", "suntar", "Сунтар", 62.15, 117.65, "gauge", "6265", 788),
    ("vilyuy", "Вилюй", "khatyrik_khomo", "Хатырык-Хомо", 63.95, 124.83, "gauge", "6266", 1480),
    ("pechora", "Печора", "ust_tsilma", "Усть-Цильма", 65.42, 52.28, "gauge", "7568", 3440),
    ("pechora", "Печора", "oksino", "Оксино", 67.63, 52.18, "gauge", "7565", 4379),
    ("n_tunguska", "Нижняя Тунгуска", "tura", "Тура", 64.27, 100.27, "gauge", "6625", 1618),
    ("n_tunguska", "Нижняя Тунгуска", "bolshoy_porog", "Большой Порог", 65.63, 90.02, "gauge", "6626", 3490),
]
FIELDS = ["river", "river_ru", "point", "name_ru", "lat", "lon", "kind", "rarctic_id", "obs_q"]

WEATHER_VARS = [  # ровно 10 переменных: больше 10 — вызов считается дороже
    ("temperature_2m_mean", "t2m_mean_c"), ("temperature_2m_min", "t2m_min_c"), ("temperature_2m_max", "t2m_max_c"),
    ("precipitation_sum", "precip_mm"), ("rain_sum", "rain_mm"), ("snowfall_sum", "snowfall_cm"),
    ("snow_depth_max", "snow_depth_max_m"), ("wind_speed_10m_max", "wind_max_ms"),
    ("wind_gusts_10m_max", "gust_max_ms"), ("wind_direction_10m_dominant", "wind_dir_deg"),
]
DAILY_COLS = ["date"] + [c for _, c in WEATHER_VARS] + ["discharge_m3s"]
RARCTIC_FILES = ["Lena", "Anadyr_and_Kolyma", "Yenisei", "Barents_Sea"]
SNAP_START, SNAP_END = "1998-06-01", "1998-08-31"   # период для выбора ячейки GloFAS
SNAP_RADIUS, SNAP_STEP = 0.10, 0.05


# ---------------- сеть ----------------
def _ssl_context():
    """Проверка сертификатов остаётся включённой. Берём свежий набор корневых сертификатов:
    certifi, если установлен, иначе файл cacert.pem рядом со скриптом (набор Mozilla из certifi)."""
    try:
        import certifi
        cafile = certifi.where()
    except ImportError:
        cafile = str(pathlib.Path(__file__).resolve().parent / "cacert.pem")
    ctx = ssl.create_default_context(cafile=cafile)
    if hasattr(ssl, "VERIFY_X509_TRUSTED_FIRST"):
        ctx.verify_flags |= ssl.VERIFY_X509_TRUSTED_FIRST
    return ctx


SSL_CTX = None


def http_get(url: str) -> bytes:
    global SSL_CTX
    if SSL_CTX is None:
        SSL_CTX = _ssl_context()
    wait = 60
    while True:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "avia-hack-rivers/1.0"})
            with urllib.request.urlopen(req, timeout=300, context=SSL_CTX) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code == 429:
                print(f"  лимит Open-Meteo ({body.strip()}); жду {wait // 60} мин и продолжаю…", flush=True)
                time.sleep(wait)
                wait = min(wait * 2, 3600)
                continue
            raise RuntimeError(f"HTTP {e.code}: {body}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                raise RuntimeError(f"Ошибка проверки сертификата: {e}. Python {sys.version.split()[0]}, {ssl.OPENSSL_VERSION}. "
                                   "Попробуйте запустить из Anaconda Prompt или обновить Python.") from e
            print(f"  сеть недоступна ({e}); повтор через 60 с…", flush=True)
            time.sleep(60)


OFFLINE = False


def cached_json(name: str, url: str):
    path = RAW / name
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if OFFLINE:
        # при сборке из папок с разных компьютеров дата окончания в имени файла может отличаться
        stem = name.rsplit("_", 1)[0] if name.count("_") >= 3 else name
        found = sorted(RAW.glob(stem + "_*.json"))
        if found:
            return json.loads(found[-1].read_text(encoding="utf-8"))
        raise FileNotFoundError(name)
    data = json.loads(http_get(url))
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(data.get("reason"))
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    time.sleep(2)
    return data


def cached_text(name: str, url: str) -> str:
    path = RAW / name
    if not path.exists():
        path.write_bytes(http_get(url))
    return path.read_text(encoding="utf-8", errors="replace")


# ---------------- R-ArcticNET ----------------
def load_rarctic():
    """{point_id: {(year, month): q}} по наблюдённым месячным расходам."""
    obs = {}
    for f in RARCTIC_FILES:
        txt = cached_text(f"rarctic_{f}.txt", f"https://www.r-arcticnet.sr.unh.edu/v4.0/AllData/{f}_Data_m3_s.txt")
        for line in txt.splitlines()[1:]:
            c = line.strip("\r").split("\t")
            if len(c) < 15:
                continue
            try:
                pid, year = str(int(float(c[0]))), int(float(c[2]))   # в части файлов год записан как «1925.000»
            except ValueError:
                continue
            for m in range(12):
                v = c[3 + m].strip()
                try:
                    fv = float(v)
                except ValueError:
                    continue
                if fv >= 0:
                    obs.setdefault(pid, {})[(year, m + 1)] = fv
    return obs


# ---------------- выбор ячейки GloFAS ----------------
def snap_cell(p, obs):
    river, _, pid, _, lat, lon, kind, rid, obs_q = p
    n = int(round(SNAP_RADIUS / SNAP_STEP))
    cand = [(round(lat + i * SNAP_STEP, 3), round(lon + j * SNAP_STEP, 3)) for i in range(-n, n + 1) for j in range(-n, n + 1)]
    q = urllib.parse.urlencode({
        "latitude": ",".join(str(a) for a, _ in cand), "longitude": ",".join(str(b) for _, b in cand),
        "daily": "river_discharge", "start_date": SNAP_START, "end_date": SNAP_END,
    })
    data = cached_json(f"snap_{river}_{pid}.json", "https://flood-api.open-meteo.com/v1/flood?" + q)
    if isinstance(data, dict):
        data = [data]
    cells = []
    for d in data:
        vals = [v for v in d["daily"]["river_discharge"] if v is not None]
        if vals:
            cells.append((round(d["latitude"], 4), round(d["longitude"], 4), st.mean(vals)))
    cells = [c for c in cells if c[2] > 0]
    if not cells:
        return None, None, "нет ячеек с расходом"
    ref = None
    if rid and rid in obs:
        summer = [obs[rid][(1998, m)] for m in (6, 7, 8) if (1998, m) in obs[rid]]
        if len(summer) == 3:
            ref, how = st.mean(summer), "наблюдения июнь–август 1998"
        else:
            allsum = [v for (y, m), v in obs[rid].items() if m in (6, 7, 8)]
            if allsum:
                ref, how = st.mean(allsum), "средний наблюдённый июнь–август за все годы"
    if ref:
        best = min(cells, key=lambda c: abs(math.log(c[2] / ref)))
        return best, ref, how
    best = max(cells, key=lambda c: c[2])
    return best, None, "наибольший расход в радиусе (наблюдений нет)"


# ---------------- выгрузка рядов ----------------
def fetch_point(p, start, end, obs):
    river, _, pid, _, lat, lon, kind, *_ = p
    wq = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
        "daily": ",".join(v for v, _ in WEATHER_VARS), "timezone": "GMT", "wind_speed_unit": "ms",
    })
    weather = cached_json(f"era5_{river}_{pid}_{start}_{end}.json", "https://archive-api.open-meteo.com/v1/archive?" + wq)
    snap = {"cell": None, "ref": None, "how": "расход не запрашивался (точка только для погоды)"}
    flood = None
    if kind in ("gauge", "route"):
        cell, ref, how = snap_cell(p, obs)
        snap = {"cell": cell, "ref": ref, "how": how}
        if cell:
            fq = urllib.parse.urlencode({"latitude": cell[0], "longitude": cell[1], "daily": "river_discharge",
                                         "start_date": start, "end_date": end})
            flood = cached_json(f"glofas_{river}_{pid}_{start}_{end}.json", "https://flood-api.open-meteo.com/v1/flood?" + fq)
    return weather, flood, snap


def daily_rows(weather, flood):
    w = weather["daily"]
    qmap = {}
    if flood:
        qmap = dict(zip(flood["daily"]["time"], flood["daily"]["river_discharge"]))
    rows = []
    for i, t in enumerate(w["time"]):
        r = {"date": t}
        for v, c in WEATHER_VARS:
            r[c] = w[v][i]
        r["discharge_m3s"] = qmap.get(t)
        rows.append(r)
    return rows


# ---------------- годовые признаки ----------------
def _num(rows, col):
    return [r[col] for r in rows if r[col] is not None]


def _sum(rows, col):
    v = _num(rows, col)
    return round(sum(v), 2) if v and len(v) >= 0.9 * len(rows) else None


def _mean(rows, col):
    v = _num(rows, col)
    return round(st.mean(v), 2) if v and len(v) >= 0.9 * len(rows) else None


def _between(rows, a: dt.date, b: dt.date):
    return [r for r in rows if a <= dt.date.fromisoformat(r["date"]) <= b]


def _complete(sub, a, b):
    return len(sub) == (b - a).days + 1


def _doy(d):
    return d.timetuple().tm_yday if d else None


SECTORS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def yearly_features(rows, q_norms):
    out = []
    years = sorted({int(r["date"][:4]) for r in rows})
    for y in years:
        f = {"year": y}
        win = _between(rows, dt.date(y - 1, 10, 1), dt.date(y, 4, 30))
        ok = _complete(win, dt.date(y - 1, 10, 1), dt.date(y, 4, 30))
        f["snowfall_oct_apr_cm"] = _sum(win, "snowfall_cm") if ok else None
        sd = _between(rows, dt.date(y - 1, 11, 1), dt.date(y, 5, 31))
        f["snow_depth_max_winter_m"] = max(_num(sd, "snow_depth_max_m"), default=None) if _complete(sd, dt.date(y - 1, 11, 1), dt.date(y, 5, 31)) else None
        melt = None
        for r in _between(rows, dt.date(y, 3, 1), dt.date(y, 7, 31)):
            if r["snow_depth_max_m"] is not None and r["snow_depth_max_m"] < 0.02:
                melt = dt.date.fromisoformat(r["date"]); break
        f["snowmelt_doy"] = _doy(melt)
        f["frost_degree_days_oct_apr"] = round(-sum(min(0, v) for v in _num(win, "t2m_mean_c")), 1) if ok else None
        yr = _between(rows, dt.date(y, 1, 1), dt.date(y, 12, 31))
        tm = [(dt.date.fromisoformat(r["date"]), r["t2m_mean_c"]) for r in yr if r["t2m_mean_c"] is not None]
        thaw = freeze = None
        for i in range(4, len(tm)):
            m5 = st.mean(v for _, v in tm[i - 4:i + 1])
            d = tm[i][0]
            if thaw is None and d.month <= 7 and m5 > 0:
                thaw = d
            if freeze is None and d >= dt.date(y, 8, 1) and m5 < 0:
                freeze = d
        f["spring_thaw_doy"] = _doy(thaw)          # первый день, когда 5-дневная средняя t > 0
        f["autumn_freeze_doy"] = _doy(freeze)      # первый день после 1 августа, когда 5-дневная средняя t < 0
        f["warm_season_days"] = (freeze - thaw).days if thaw and freeze else None
        for name, a, b in [("may_sep", (5, 1), (9, 30)), ("jun_sep", (6, 1), (9, 30)), ("jul_aug", (7, 1), (8, 31))]:
            sub = _between(rows, dt.date(y, *a), dt.date(y, *b))
            okk = _complete(sub, dt.date(y, *a), dt.date(y, *b))
            f[f"precip_{name}_mm"] = _sum(sub, "precip_mm") if okk else None
            f[f"rain_{name}_mm"] = _sum(sub, "rain_mm") if okk else None
        jja = _between(rows, dt.date(y, 6, 1), dt.date(y, 8, 31))
        f["t2m_mean_jja_c"] = _mean(jja, "t2m_mean_c") if _complete(jja, dt.date(y, 6, 1), dt.date(y, 8, 31)) else None
        nav = _between(rows, dt.date(y, 7, 1), dt.date(y, 9, 30))
        nav_ok = _complete(nav, dt.date(y, 7, 1), dt.date(y, 9, 30))
        f["wind_max_mean_jul_sep_ms"] = _mean(nav, "wind_max_ms") if nav_ok else None
        f["days_wind_ge10_jul_sep"] = sum(1 for r in nav if (r["wind_max_ms"] or 0) >= 10) if nav_ok else None
        f["days_gust_ge15_jul_sep"] = sum(1 for r in nav if (r["gust_max_ms"] or 0) >= 15) if nav_ok else None
        strong = [r for r in nav if (r["wind_max_ms"] or 0) >= 10 and r["wind_dir_deg"] is not None]
        for s in SECTORS:
            f[f"strong_wind_days_{s}"] = sum(1 for r in strong if SECTORS[int(((r["wind_dir_deg"] + 22.5) % 360) // 45)] == s) if nav_ok else None
        # расход
        if any(r["discharge_m3s"] is not None for r in rows):
            if _complete(yr, dt.date(y, 1, 1), dt.date(y, 12, 31)):
                f["q_mean_year"] = _mean(yr, "discharge_m3s")
                qq = [(r["discharge_m3s"], r["date"]) for r in yr if r["discharge_m3s"] is not None]
                if qq:
                    mx = max(qq)
                    f["q_peak"] = round(mx[0], 1)
                    f["q_peak_doy"] = _doy(dt.date.fromisoformat(mx[1]))
            for m, nm in [(6, "jun"), (7, "jul"), (8, "aug"), (9, "sep")]:
                sub = [r for r in yr if int(r["date"][5:7]) == m]
                full = len(sub) == (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.date(y, m, 1)).days
                f[f"q_mean_{nm}"] = _mean(sub, "discharge_m3s") if full else None
            if nav_ok:
                qn = _num(nav, "discharge_m3s")
                f["q_min_jul_sep"] = round(min(qn), 1) if qn else None
                if q_norms:
                    f["low_water_days_jul_sep"] = sum(1 for v in qn if v < q_norms["p20_jul_sep"])
            if q_norms and f.get("q_mean_aug") is not None and q_norms["median_aug"]:
                f["q_aug_vs_norm"] = round(f["q_mean_aug"] / q_norms["median_aug"], 3)
        out.append(f)
    return out


def q_norms_of(rows, start_year=1997, end_year=2026):
    nav = [r["discharge_m3s"] for r in rows if r["discharge_m3s"] is not None
           and 7 <= int(r["date"][5:7]) <= 9 and start_year <= int(r["date"][:4]) <= end_year]
    augs = {}
    for r in rows:
        if r["discharge_m3s"] is not None and r["date"][5:7] == "08":
            augs.setdefault(r["date"][:4], []).append(r["discharge_m3s"])
    aug_means = [st.mean(v) for v in augs.values() if len(v) == 31]
    if len(nav) < 100 or not aug_means:
        return None
    nav.sort()
    return {"p20_jul_sep": nav[int(0.2 * len(nav))], "median_aug": st.median(aug_means)}


# ---------------- запись ----------------
def write_csv(path, rows, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})


def build(points, start, end, obs, fetch=True):
    all_yearly = []
    by_river = {}
    for p in points:
        by_river.setdefault(p[0], []).append(p)
    for river, pts in by_river.items():
        rdir = OUT / "rivers" / river
        prow, yearly_all, valid = [], [], []
        for p in pts:
            d = dict(zip(FIELDS, p))
            print(f"• {p[1]} — {p[3]}", flush=True)
            try:
                weather, flood, snap = fetch_point(p, start, end, obs)
            except FileNotFoundError as e:
                print(f"  нет скачанных данных ({e}), пропуск"); continue
            rows = daily_rows(weather, flood)
            write_csv(rdir / "daily" / f"{p[2]}.csv", rows, DAILY_COLS)
            norms = q_norms_of(rows) if flood else None
            feats = yearly_features(rows, norms)
            for f in feats:
                f.update({"river": river, "river_ru": p[1], "point": p[2], "name_ru": p[3]})
            yearly_all += feats
            cell = snap["cell"]
            d.update({"era5_lat": weather.get("latitude"), "era5_lon": weather.get("longitude"),
                      "glofas_lat": cell[0] if cell else None, "glofas_lon": cell[1] if cell else None,
                      "glofas_mean_jja_1998": round(cell[2], 1) if cell else None,
                      "obs_ref_jja": round(snap["ref"], 1) if snap["ref"] else None, "snap_method": snap["how"],
                      "days": len(rows), "first_date": rows[0]["date"] if rows else None,
                      "last_date": rows[-1]["date"] if rows else None,
                      "q_p20_jul_sep": round(norms["p20_jul_sep"], 1) if norms else None,
                      "q_median_aug": round(norms["median_aug"], 1) if norms else None})
            prow.append(d)
            if p[7] and p[7] in obs and flood:
                gm = {}
                for r in rows:
                    if r["discharge_m3s"] is not None:
                        gm.setdefault((int(r["date"][:4]), int(r["date"][5:7])), []).append(r["discharge_m3s"])
                for (y, m), v in sorted(obs[p[7]].items()):
                    if (y, m) in gm:
                        g = st.mean(gm[(y, m)])
                        valid.append({"point": p[2], "year": y, "month": m, "observed_m3s": v,
                                      "glofas_m3s": round(g, 1), "ratio": round(g / v, 3) if v else None})
        if not prow:
            continue
        pcols = FIELDS + ["era5_lat", "era5_lon", "glofas_lat", "glofas_lon", "glofas_mean_jja_1998", "obs_ref_jja",
                          "snap_method", "days", "first_date", "last_date", "q_p20_jul_sep", "q_median_aug"]
        write_csv(rdir / "points.csv", prow, pcols)
        ycols = ["river", "river_ru", "point", "name_ru"] + [k for k in yearly_all[0] if k not in ("river", "river_ru", "point", "name_ru")]
        allkeys = []
        for f in yearly_all:
            for k in f:
                if k not in allkeys:
                    allkeys.append(k)
        ycols = ["river", "river_ru", "point", "name_ru", "year"] + [k for k in allkeys if k not in ("river", "river_ru", "point", "name_ru", "year")]
        write_csv(rdir / "yearly_features.csv", yearly_all, ycols)
        all_yearly += yearly_all
        obs_rows = [{"point": p[2], "rarctic_id": p[7], "year": y, "month": m, "observed_m3s": v}
                    for p in pts if p[7] and p[7] in obs for (y, m), v in sorted(obs[p[7]].items())]
        write_csv(rdir / "observed_monthly.csv", obs_rows, ["point", "rarctic_id", "year", "month", "observed_m3s"])
        write_csv(rdir / "glofas_vs_observed.csv", valid, ["point", "year", "month", "observed_m3s", "glofas_m3s", "ratio"])
        oc = OUT / "outcomes_by_year.csv"
        if oc.exists():
            with open(oc, encoding="utf-8-sig") as fh:
                rd = list(csv.DictReader(fh))
            sub = [r for r in rd if r["river"] == river]
            if sub:
                write_csv(rdir / "outcomes.csv", sub, list(rd[0].keys()))
    if all_yearly:
        allkeys = []
        for f in all_yearly:
            for k in f:
                if k not in allkeys:
                    allkeys.append(k)
        cols = ["river", "river_ru", "point", "name_ru", "year"] + [k for k in allkeys if k not in ("river", "river_ru", "point", "name_ru", "year")]
        write_csv(OUT / "all_rivers_yearly.csv", all_yearly, cols)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="1997-01-01")
    ap.add_argument("--end", default=(dt.date.today() - dt.timedelta(days=7)).isoformat())
    ap.add_argument("--part", default="1/1", help="k/n — обработать k-ю часть рек из n")
    ap.add_argument("--rivers", default="", help="через запятую: lena,yana,…")
    ap.add_argument("--points", default="", help="через запятую: только эти точки (например ubileinaya,tabaga)")
    ap.add_argument("--only-build", action="store_true", help="не скачивать, собрать из кэша")
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    k, n = (int(x) for x in a.part.split("/"))
    rivers = list(dict.fromkeys(p[0] for p in POINTS))
    mine = {r for i, r in enumerate(rivers) if i % n == k - 1}   # делим по рекам, чтобы река целиком была на одном компьютере
    pts = [p for p in POINTS if p[0] in mine]
    if a.rivers:
        keep = set(a.rivers.split(","))
        pts = [p for p in pts if p[0] in keep]
    if a.points:
        keepp = set(a.points.split(","))
        pts = [p for p in POINTS if p[2] in keepp]
    global OFFLINE
    OFFLINE = a.only_build
    print(f"Python {sys.version.split()[0]}, {ssl.OPENSSL_VERSION}")
    print(f"Рек: {len({p[0] for p in pts})}, точек: {len(pts)}; период {a.start} — {a.end}")
    obs = load_rarctic()
    build(pts, a.start, a.end, obs, fetch=not a.only_build)
    print("Готово. Таблицы в", OUT)


if __name__ == "__main__":
    main()
