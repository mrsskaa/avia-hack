<div align="center">

<img src="docs/readme/banner.png" alt="Northway: условия меняются, план поставок тоже" width="100%">

<br>
<br>

  <a href="http://84.201.156.226/app"><img alt="Открыть демо" src="https://img.shields.io/badge/%D0%9E%D1%82%D0%BA%D1%80%D1%8B%D1%82%D1%8C_%D0%B4%D0%B5%D0%BC%D0%BE-00B4FB?style=for-the-badge&logo=googlemaps&logoColor=white"></a>
  <a href="http://84.201.156.226/"><img alt="Лендинг" src="https://img.shields.io/badge/%D0%9B%D0%B5%D0%BD%D0%B4%D0%B8%D0%BD%D0%B3-0C1820?style=for-the-badge&logo=googlechrome&logoColor=white"></a>
  <a href="#быстрый-старт"><img alt="Быстрый старт" src="https://img.shields.io/badge/%D0%91%D1%8B%D1%81%D1%82%D1%80%D1%8B%D0%B9_%D1%81%D1%82%D0%B0%D1%80%D1%82-2B2D30?style=for-the-badge&logo=docker&logoColor=white"></a>
  <a href="#как-устроен-расчёт"><img alt="Как устроен расчёт" src="https://img.shields.io/badge/%D0%9A%D0%B0%D0%BA_%D1%83%D1%81%D1%82%D1%80%D0%BE%D0%B5%D0%BD_%D1%80%D0%B0%D1%81%D1%87%D1%91%D1%82-2B2D30?style=for-the-badge&logo=python&logoColor=white"></a>

<br>
<br>

<img alt="React" src="https://img.shields.io/badge/React-19-0C1820?style=flat-square&logo=react&logoColor=white"> <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-strict-0C1820?style=flat-square&logo=typescript&logoColor=white"> <img alt="Vite" src="https://img.shields.io/badge/Vite-8-0C1820?style=flat-square&logo=vite&logoColor=white"> <img alt="Leaflet" src="https://img.shields.io/badge/Leaflet-0C1820?style=flat-square&logo=leaflet&logoColor=white"> <img alt="Python" src="https://img.shields.io/badge/Python-3.13-0C1820?style=flat-square&logo=python&logoColor=white"> <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0C1820?style=flat-square&logo=fastapi&logoColor=white"> <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-17-0C1820?style=flat-square&logo=postgresql&logoColor=white"> <img alt="CatBoost" src="https://img.shields.io/badge/CatBoost-%D0%BF%D1%80%D0%BE%D0%B3%D0%BD%D0%BE%D0%B7_%D0%B2%D0%BE%D0%B4%D1%8B-0C1820?style=flat-square&logo=catboost&logoColor=white"> <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-0C1820?style=flat-square&logo=docker&logoColor=white">

<a href="https://github.com/mrsskaa/avia-hack/actions/workflows/deploy.yml"><img alt="Deploy" src="https://github.com/mrsskaa/avia-hack/actions/workflows/deploy.yml/badge.svg?branch=develop"></a>

<sub>Кейс-чемпионат МАИ, кейс «Северный завоз» от Т1 · команда <b>NaN-stop</b></sub>

</div>

---

## Что это

**Northway** заранее показывает, какая поставка в северный посёлок может не успеть, и сравнивает варианты, как её спасти: по сроку, цене и ограничениям.

| 2,9 тыс. | 2,1 млн | ≈ 4 млн т |
|:---:|:---:|:---:|
| населённых пунктов в зоне завоза | жителей | грузов в год |

Пилот — коридор Яны: Якутск → Лена → море Лаптевых → бар Яны → Нижнеянск → Усть-Куйга → Батагай. Здесь танкеру с осадкой 290 см нужно пройти бар, где глубина к августу падает. Опоздание на две недели стоит целого года, а спасают такой срыв авиацией, в разы дороже.

> [!NOTE]
> Демо работает на синтетических оперативных данных. Всё придуманное помечено в базе флагом `assumption` и подписано в интерфейсе. Справочник коридора (участки, плановые глубины, ограничения осадки) взят из открытых документов Росморречфлота и Минтранса, у каждой записи есть ссылка на источник.

## Как выглядит

<table>
  <tr>
    <td width="50%"><img src="docs/readme/app-map.png" alt="Оперативная карта и карточка поставки NH-014"></td>
    <td width="50%"><img src="docs/readme/app-variants.png" alt="Варианты манёвра для NH-014"></td>
  </tr>
  <tr>
    <td align="center"><b>Карта и поставка.</b> Маршруты по руслам Лены и Яны, проблемный участок отмечен красным</td>
    <td align="center"><b>Варианты.</b> Расчёт предлагает манёвры, лучший помечен «Рекомендуется»</td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/readme/app-forecast.png" alt="Прогноз доступной глубины на баре Яны"></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><b>Прогноз.</b> Доступная глубина на баре Яны против осадки судна с запасом под килем</td>
  </tr>
</table>

## Как работает

Воду нельзя посчитать формулой, поэтому для неё ML. Всё остальное — осадка, окна, суда, сроки и цена — считается алгоритмами, прозрачно и одинаково на одних и тех же входах.

```mermaid
flowchart LR
    W["Погода, снег, сток,<br/>гидропосты"] --> ML
    subgraph ML["ML · прогноз воды"]
      CB["CatBoost Regressor<br/>глубина по дням + границы"]
    end
    S["Поставки, суда,<br/>события, справочник"] --> ALG
    ML --> ALG
    subgraph ALG["Алгоритмы · расчётный модуль"]
      SIM["Моделирование плана<br/>по плечам"] --> VAR["Перебор манёвров"] --> RANK["Сравнение<br/>вариантов"]
    end
    ALG --> UI["Карта, карточка,<br/>сценарии"]
```

<table>
  <tr>
    <th width="50%">ML: прогноз уровня воды</th>
    <th width="50%">Алгоритмы: расчётный модуль</th>
  </tr>
  <tr valign="top">
    <td>
      <b>CatBoost Regressor</b>, обучение на пуле рек и гидропостов
      <ul>
        <li>погода: температура, осадки, снегозапас</li>
        <li>сток выше по реке</li>
        <li>география: участок, перекат, гидропост</li>
        <li>сезон и дата</li>
      </ul>
      → глубина на перекате по дням с нижней и верхней границей
    </td>
    <td>
      <b>Правила и перебор</b>, без обучения
      <ul>
        <li>осадка судна от загрузки и запас под килем 10 см</li>
        <li>окна навигации и ограничения участков</li>
        <li>тип груза, объём, срок и приоритет</li>
        <li>грузоподъёмность и занятость судов</li>
      </ul>
      → успеет ли поставка и варианты манёвра с ценой и сроком
    </td>
  </tr>
</table>

> [!IMPORTANT]
> Сейчас прогноз воды отдаёт `SyntheticForecastProvider`. Модель CatBoost подключается реализацией того же протокола `ForecastProvider` (см. [контракт ML](#контракт-ml-forecastprovider)), остальной код не меняется.

## Быстрый старт

**Всё сразу в Docker** — база, API и фронт одной командой:

```sh
cp .env.example .env
docker compose up --build --wait
```

| Что | Адрес |
|---|---|
| Приложение | <http://localhost:8080/app> |
| Лендинг | <http://localhost:8080/> |
| Swagger API | <http://127.0.0.1:8000/docs> |

Остановить: `docker compose down` (данные базы сохраняются в томе).

<details>
<summary><b>Фронт в режиме разработки</b> (горячая перезагрузка)</summary>

<br>

```sh
docker compose up -d --wait db api      # база и API
cd frontend && npm ci && npm run dev    # UI на http://localhost:5173/app
```

Vite проксирует `/api` на `:8000`. Другой адрес задаётся `VITE_API_PROXY` (прокси в dev) или `VITE_API_BASE_URL` (если фронт и API на разных хостах). Нужен Node.js 22.12+.

</details>

<details>
<summary><b>Бэкенд без Docker</b></summary>

<br>

Нужен PostgreSQL с настройками из `.env.example`.

```sh
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head && python -m app.corridors.load && python -m app.operations.load
uvicorn app.main:app --port 8000
```

</details>

При старте контейнер API применяет миграции и загружает справочник коридора и демо-данные. Загрузки идемпотентны: повторный запуск обновляет те же записи и не трогает расчёты и сохранённые сценарии.

## Деплой

Каждый пуш в `develop` сам выкладывается на сервер через [GitHub Actions](.github/workflows/deploy.yml): код уходит по SSH, контейнеры пересобираются, проверяется `/health`. Файл `.env` с паролем базы на сервере не трогается.

| Секрет репозитория | Что в нём |
|---|---|
| `DEPLOY_HOST` | адрес сервера |
| `DEPLOY_USER` | пользователь SSH |
| `DEPLOY_SSH_KEY` | приватный ключ для деплоя |

Первичная настройка сервера и запуск вручную описаны в [`deploy/README.md`](deploy/README.md).

## Как устроен расчёт

`backend/app/operations/engine.py` — чистая функция без базы и часов. На тех же входах она даёт те же числа. Каждый расчёт сохраняется вместе с SHA-256 снимка входов и версией алгоритма, поэтому повторный запрос возвращает тот же результат.

1. **Где сейчас груз.** Положение восстанавливается по событиям `departed`/`arrived`, известным на момент решения. Будущее в расчёт не подглядывает.
2. **Пройдёт ли исходный план.** Моделирование по плечам: перевалка, ожидание, занятость судов, окно навигации, осадка по загрузке плюс запас под килем против прогнозной глубины каждого участка на каждый день прохода.
3. **Какие есть манёвры.** Перебор даты выхода, недогруз с перевалкой остатка на лихтер, другое судно (при необходимости несколькими рейсами). Судно поставки с более низким приоритетом можно забрать — затронутая поставка показывается.
4. **Какой лучше.** Сначала выполнимые; больше тонн к сроку; меньше недовоз; раньше завершение; известная цена раньше неизвестной; дешевле; меньше затронутых поставок.

<details>
<summary><b>Как обрабатываются неполные данные</b></summary>

<br>

- нет прогноза на участок, длины плеча или осадки судна → статус «недостаточно данных» и какого поля не хватает;
- неизвестна цена → `cost_rub: null`, вариант остаётся, но стоит ниже вариантов с известной ценой;
- последняя отметка по поставке старше порога → «данные устарели»;
- прогноз уровня на посту без привязки к глубине участка → `availability: needs_mapping` и понятная причина.

`result_status` расчёта: `alternatives`, `no_feasible_alternative` (причины в `rejected`), `insufficient_data`, `not_needed`.

</details>

### Контракт ML: ForecastProvider

Запрос: `corridor_id`, `segment_id`, момент решения, горизонт. Модель подключается реализацией протокола в `backend/app/operations/forecast.py`.

```json
{"corridor_id": "yana", "segment_id": "yana-bar", "metric": "available_depth", "unit": "cm",
 "issued_at": "2026-08-05T06:00:00+09:00", "source": "northway-synthetic", "version": "synthetic-0.1",
 "availability": "ok", "reason": "",
 "points": [{"date": "2026-08-06", "value": 313.3, "lower": 308.7, "upper": 317.9, "observed": false}]}
```

<details>
<summary><b>API</b> <code>/api/v1</code></summary>

<br>

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/corridors` | Список коридоров |
| GET | `/corridors/{id}` | Справочник: узлы, участки, навигационные записи, источники |
| GET | `/corridors/{id}/network` | Узлы с координатами и плечи с геометрией `[lat, lng]` |
| GET | `/shipments?corridor_id=yana&as_of=2026-08-05` | Поставки со статусом на дату среза |
| GET | `/shipments/{id}?as_of=` | Карточка: этапы, положение груза, исходный план |
| GET | `/shipments/{id}/forecast?as_of=` | Прогноз глубины по лимитирующему плечу и порог осадки |
| GET | `/forecasts?corridor_id=&segment_id=&as_of=&horizon_days=` | Сырой ответ ForecastProvider |
| POST | `/calculations` `{shipment_id, as_of}` | Расчёт. 201 — новый, 200 — те же входы уже считались |
| GET | `/calculations/{id}` | Сохранённый расчёт с вариантами |
| GET · POST · DELETE | `/scenarios` | Сохранённые варианты. Повтор возвращает ту же запись |
| GET | `/health` | Проверка API и базы |

Срез `as_of` — 06:00 по Якутску.

</details>

## Демо за 2 минуты

1. Откройте [демо](http://84.201.156.226/app) и выберите **NH-014** — дизельное топливо для котельных Батагая, статус «Риск задержки».
2. Вкладка **«Прогноз»**: глубина на баре Яны против порога 300 см (осадка 290 + запас 10).
3. Вкладка **«Варианты»**: выберите вариант, раскройте «Подробнее» и нажмите **«Сохранить сценарий»**. Он появится в разделе «Сценарии».
4. Сдвиньте дату на шкале внизу и пересчитайте: карта, список и карточка получают один и тот же срез.

<details>
<summary><b>Результат расчёта для NH-014 на 05.08.2026</b> (синтетика)</summary>

<br>

| Вариант | Тонн к сроку 28.08 | Завершение | Стоимость, млн ₽ |
|---|---:|---|---:|
| Исходный план | 0 | проход невозможен | неизвестна |
| Ранняя отправка 06.08 | 3 200 | 15.08 | 11,5 |
| Недогруз до 2 740 т + лихтеры | 3 200 | 28.08 | 26,4 |
| Весь груз лихтерами, 3 рейса | 0 | 02.09 | 30,8 |
| Перенос выхода на 30.08 | 0 | 08.09 | 39,1 |

Другие показательные поставки: **NH-021** — выполнимой альтернативы нет; **NH-025** — недостаточно данных.

</details>

<details>
<summary><b>Допущения демо и что нужно для реальной проверки</b></summary>

<br>

Придумано командой и помечено `assumption: true`:

- поставки, события, суда, вместимость, линейная зависимость осадки от загрузки, скорости и ставки;
- тарифы зимника и авиации, перевалка, запас под килем 10 см;
- синтетические ряды доступной глубины; скачок 1 сентября — эффект дноуглубления из АТ-442-р;
- линии рек взяты из Natural Earth 10m: на крупном масштабе они могут отходить от русла на подложке на несколько километров.

Нужно для ретроспективной проверки:

- суточные уровни на гидропостах Яны и Лены (Якутское УГМС) и привязка уровней к глубинам перекатов;
- рейсы и отметки судов (ЛОРП, АИС) со временем, когда отметка стала известна;
- фактические осадки и загрузка, тарифы перевозчиков, сроки зимников;
- план-факт завоза по получателям на промежуточные даты.

</details>

## Структура

```text
backend/
  app/corridors/      справочник коридора из открытых документов
  app/operations/     поставки, прогноз, расчётный модуль, сценарии
  migrations/         миграции Alembic
  tests/              тесты расчёта и API
frontend/src/
  pages/landing/      лендинг
  pages/app/          рабочее место: карта, поставки, сценарии
  map/                карта на Leaflet
  api/                клиент API и адаптер к интерфейсу
research/             исследования кейса, ML-эксперимент, данные по портам
deploy/               первый запуск на сервере
```

## Проверки

```sh
cd backend && pytest              # тесты расчёта + интеграционные на PostgreSQL
npm --prefix frontend run check   # типы, ESLint, форматирование, сборка
```

## Команда NaN-stop

| | Роль | Зона |
|---|---|---|
| **Мария Бурцева** | Аналитика · Дизайн · Frontend | исследование кейса, интерфейс, карта и сценарии |
| **Егор Демидов** | Backend | API, база данных, справочник коридора |
| **Давид Петросян** | Данные · ML | датасет, модель, эксперимент «нужен ли ML» |
| **Константин Меняев** | Product Manager | структура питча, слайды, расчёт эффекта |

<div align="center">
<br>
<a href="http://84.201.156.226/app"><img alt="Открыть демо" src="https://img.shields.io/badge/%D0%9E%D1%82%D0%BA%D1%80%D1%8B%D1%82%D1%8C_Northway-00B4FB?style=for-the-badge&logo=googlemaps&logoColor=white"></a>
</div>
