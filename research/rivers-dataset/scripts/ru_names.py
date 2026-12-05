"""Русские названия столбцов и значений датасета.

В исходных CSV названия английские — так их проще использовать в коде.
Для просмотра и отчётов:

    from ru_names import to_ru
    yearly_ru = to_ru(yearly)
"""
import pandas as pd

COLUMNS = {
    # общие
    "river": "Река (код)", "river_ru": "Река", "point": "Точка (код)", "name_ru": "Точка", "year": "Год",
    "date": "Дата",
    # годовые признаки — снег
    "snowfall_oct_apr_cm": "Снегопад за зиму (окт–апр), см",
    "snow_depth_max_winter_m": "Макс. высота снега за зиму, м",
    "snowmelt_doy": "День схода снега (день года)",
    "frost_degree_days_oct_apr": "Сумма мороза за зиму (окт–апр), °C·дни",
    # температура
    "spring_thaw_doy": "Весенний переход через 0 °C (день года)",
    "autumn_freeze_doy": "Осенний переход через 0 °C (день года)",
    "warm_season_days": "Длина тёплого сезона, дней",
    "t2m_mean_jja_c": "Средняя температура лета (июн–авг), °C",
    # осадки
    "precip_may_sep_mm": "Осадки май–сентябрь, мм", "rain_may_sep_mm": "Дождь май–сентябрь, мм",
    "precip_jun_sep_mm": "Осадки июнь–сентябрь, мм", "rain_jun_sep_mm": "Дождь июнь–сентябрь, мм",
    "precip_jul_aug_mm": "Осадки июль–август, мм", "rain_jul_aug_mm": "Дождь июль–август, мм",
    # ветер
    "wind_max_mean_jul_sep_ms": "Средний макс. ветер июль–сентябрь, м/с",
    "days_wind_ge10_jul_sep": "Дней с ветром ≥10 м/с (июль–сентябрь)",
    "days_gust_ge15_jul_sep": "Дней с порывами ≥15 м/с (июль–сентябрь)",
    "strong_wind_days_N": "Дней сильного ветра: северный",
    "strong_wind_days_NE": "Дней сильного ветра: северо-восточный",
    "strong_wind_days_E": "Дней сильного ветра: восточный",
    "strong_wind_days_SE": "Дней сильного ветра: юго-восточный",
    "strong_wind_days_S": "Дней сильного ветра: южный",
    "strong_wind_days_SW": "Дней сильного ветра: юго-западный",
    "strong_wind_days_W": "Дней сильного ветра: западный",
    "strong_wind_days_NW": "Дней сильного ветра: северо-западный",
    # расход
    "q_mean_year": "Средний расход за год, м³/с",
    "q_peak": "Пиковый расход, м³/с", "q_peak_doy": "День пика расхода (день года)",
    "q_mean_jun": "Средний расход в июне, м³/с", "q_mean_jul": "Средний расход в июле, м³/с",
    "q_mean_aug": "Средний расход в августе, м³/с", "q_mean_sep": "Средний расход в сентябре, м³/с",
    "q_min_jul_sep": "Мин. расход июль–сентябрь, м³/с",
    "low_water_days_jul_sep": "Маловодных дней июль–сентябрь",
    "q_aug_vs_norm": "Август к норме (1 = норма)",
    # суточные ряды
    "t2m_mean_c": "Температура средняя, °C", "t2m_min_c": "Температура мин., °C", "t2m_max_c": "Температура макс., °C",
    "precip_mm": "Осадки, мм", "rain_mm": "Дождь, мм", "snowfall_cm": "Снегопад, см",
    "snow_depth_max_m": "Высота снега, м", "wind_max_ms": "Ветер макс., м/с", "gust_max_ms": "Порывы макс., м/с",
    "wind_dir_deg": "Направление ветра, °", "discharge_m3s": "Расход воды, м³/с",
    # точки
    "lat": "Широта поста", "lon": "Долгота поста", "kind": "Тип точки", "rarctic_id": "Код поста R-ArcticNET",
    "obs_q": "Наблюдённый среднегодовой расход, м³/с", "era5_lat": "Широта ячейки ERA5", "era5_lon": "Долгота ячейки ERA5",
    "glofas_lat": "Широта ячейки GloFAS", "glofas_lon": "Долгота ячейки GloFAS",
    "glofas_mean_jja_1998": "GloFAS июнь–август 1998, м³/с", "obs_ref_jja": "Наблюдения июнь–август (эталон), м³/с",
    "snap_method": "Как выбрана ячейка GloFAS", "days": "Дней в ряду", "first_date": "Первая дата", "last_date": "Последняя дата",
    "q_p20_jul_sep": "Порог маловодья (20-й процентиль июль–сентябрь), м³/с", "q_median_aug": "Норма августа (медиана), м³/с",
    # итоги навигаций
    "metric": "Показатель", "value": "Значение", "unit": "Единица", "scope": "Что входит", "as_of": "На дату",
    "details": "Подробности", "method": "Как получено", "source_name": "Источник", "source_url": "Ссылка",
    # сверка
    "month": "Месяц", "observed_m3s": "Наблюдённый расход, м³/с", "glofas_m3s": "Расход GloFAS, м³/с",
    "ratio": "GloFAS / наблюдения",
}

VALUES = {
    "kind": {"gauge": "гидропост", "route": "маршрутная точка", "weather": "только погода"},
    "metric": {
        "delivered_pct": "Доставлено, % плана",
        "delivered_pct_snapshot": "Доставлено, % плана (промежуточный срез)",
        "shipped_pct_snapshot": "Отгружено, % плана (промежуточный срез)",
        "navigable_pct_no_restriction": "Дней навигации без ограничений по осадке, %",
        "season_end_planned": "Плановое закрытие навигации",
        "last_river_delivery": "Последний речной завоз",
    },
}

POINT_NAMES = {
    "dzhangky": "Джангкы (у Усть-Куйги)", "ubileinaya": "Юбилейная", "yana_bar": "Бар Яны",
    "vorontsovo": "Воронцово", "tabaga": "Табага (Якутск)", "kolymskoye": "Колымское", "tura": "Тура",
}
RIVER_NAMES = {"yana": "Яна", "indigirka": "Индигирка", "lena": "Лена", "kolyma": "Колыма",
               "n_tunguska": "Нижняя Тунгуска", "arctic_yakutia": "Арктические реки Якутии",
               "vilyuy": "Вилюй", "aldan": "Алдан", "pechora": "Печора"}


def to_ru(df: pd.DataFrame) -> pd.DataFrame:
    """Копия таблицы с русскими значениями и названиями столбцов (коды остаются в столбцах «… (код)»)."""
    out = df.copy()
    for col, mp in VALUES.items():
        if col in out:
            out[col] = out[col].map(lambda v: mp.get(v, v))
    if "river" in out and "river_ru" not in out:
        out.insert(out.columns.get_loc("river") + 1, "river_ru", out["river"].map(RIVER_NAMES))
    if "point" in out and "name_ru" not in out:
        out.insert(out.columns.get_loc("point") + 1, "name_ru", out["point"].map(POINT_NAMES))
    return out.rename(columns=COLUMNS)
