<div align="center">

<img src="docs/readme/hero.png" alt="Northway — условия меняются, план поставок тоже" width="100%">

<br>

<a href="http://84.201.156.226/app"><img src="docs/readme/btn-demo.png" alt="Открыть Northway" height="92"></a>
<a href="http://84.201.156.226/"><img src="docs/readme/btn-landing.png" alt="Лендинг" height="92"></a>
<a href="#быстрый-старт"><img src="docs/readme/btn-start.png" alt="Быстрый старт" height="92"></a>

<a href="https://github.com/mrsskaa/avia-hack/actions/workflows/deploy.yml"><img alt="Deploy" src="https://github.com/mrsskaa/avia-hack/actions/workflows/deploy.yml/badge.svg?branch=develop"></a>

</div>

<br>

**Northway** заранее показывает, какая поставка в северный посёлок может не успеть, и сравнивает варианты, как её спасти: по сроку, цене и ограничениям. Пилот — коридор Яны: Якутск → Лена → море Лаптевых → бар Яны → Нижнеянск → Усть-Куйга → Батагай. Танкеру с осадкой 290 см нужно пройти бар, где к августу падает глубина. Опоздание на две недели стоит целого года, а спасают такой срыв авиацией, в разы дороже.

<img src="docs/readme/showcase.png" alt="Рабочее место Northway: карта коридора, варианты манёвра и прогноз глубины" width="100%">

> [!NOTE]
> Оперативные данные в демо синтетические: всё придуманное помечено флагом `assumption` и подписано в интерфейсе. Справочник коридора — участки, плановые глубины, ограничения осадки — взят из открытых документов Росморречфлота и Минтранса, у каждой записи есть ссылка на источник.

<br>

## Как это работает

<img src="docs/readme/how.png" alt="ML прогнозирует уровень воды, расчётный модуль считает осадку, окна, суда и сроки" width="100%">

<br>

<details>
<summary><b>Как устроен расчёт</b></summary>

<br>

`backend/app/operations/engine.py` — чистая функция без базы и часов: на тех же входах она даёт те же числа. Каждый расчёт сохраняется вместе с SHA-256 снимка входов и версией алгоритма, повторный запрос возвращает тот же результат.

1. **Где сейчас груз.** Положение восстанавливается по событиям, известным на момент решения. Будущее в расчёт не подглядывает.
2. **Пройдёт ли исходный план.** Моделирование по плечам: перевалка, ожидание, занятость судов, окно навигации, осадка по загрузке плюс запас под килем против прогнозной глубины каждого участка на каждый день прохода.
3. **Какие есть манёвры.** Перебор даты выхода, недогруз с перевалкой остатка на лихтер, другое судно, при необходимости несколькими рейсами.
4. **Какой лучше.** Сначала выполнимые; больше тонн к сроку; меньше недовоз; раньше завершение; известная цена раньше неизвестной; дешевле; меньше затронутых поставок.

**Неполные данные не угадываются:** нет прогноза, длины плеча или осадки судна — статус «недостаточно данных» с названием поля; неизвестна цена — `cost_rub: null`, такой вариант стоит ниже вариантов с известной ценой; старая отметка — «данные устарели».

</details>

## Агент-объяснятор

В карточке поставки откройте «Спросить Northway». Агент объясняет риск, сравнивает
уже рассчитанные варианты и выполняет пробный пересчёт без сохранения. Для
пересчёта укажите сдвиг в днях, новый объём в тоннах или название судна.

Достаточно обычного запуска через Docker Compose. Без ключа работает ответ по
шаблону из тех же расчётов. Для ответов через внешний сервис задайте в `.env`
`LLM_BASE_URL` (базовый OpenAI-совместимый адрес), `LLM_API_KEY` и `LLM_MODEL`.
Модель должна поддерживать вызов функций. `LLM_TIMEOUT_S` ограничивает время
ожидания (по умолчанию 30 секунд). Настройки получает только контейнер API.

На сервере добавьте эти переменные в `~/northway/.env` и пересоздайте контейнер
API. Так Compose подхватит изменённые значения:

```sh
cd ~/northway
docker compose -f compose.yaml -f compose.server.yaml up -d --force-recreate api
```

`POST /api/v1/assistant/ask` принимает `shipment_id`, `question`, необязательный
`calculation_id` и до шести сообщений `history`. Параметры запроса `as_of` и
`variant_id` позволяют пояснить текущий срез и выбранный вариант. Ответ содержит
`answer`, `facts`, `tools_used` и режим `llm` или `fallback`.

<details>
<summary><b>Контракт ML: ForecastProvider</b></summary>

<br>

Запрос: `corridor_id`, `segment_id`, момент решения, горизонт. CatBoost подключается реализацией протокола в `backend/app/operations/forecast.py`, остальной код не меняется.

```json
{"corridor_id": "yana", "segment_id": "yana-bar", "metric": "available_depth", "unit": "cm",
 "issued_at": "2026-08-05T06:00:00+09:00", "source": "northway-synthetic", "version": "synthetic-0.1",
 "availability": "ok", "reason": "",
 "points": [{"date": "2026-08-06", "value": 313.3, "lower": 308.7, "upper": 317.9, "observed": false}]}
```

</details>

<br>

## Быстрый старт

База, API и интерфейс — одной командой:

```sh
cp .env.example .env
docker compose up --build --wait
```

| Приложение | Лендинг | Swagger API |
|:---:|:---:|:---:|
| [localhost:8080/app](http://localhost:8080/app) | [localhost:8080](http://localhost:8080/) | [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |

Остановить — `docker compose down`, данные базы сохранятся в томе.

<details>
<summary><b>Интерфейс в режиме разработки</b></summary>

<br>

```sh
docker compose up -d --wait db api      # база и API
cd frontend && npm ci && npm run dev    # http://localhost:5173/app
```

Vite проксирует `/api` на `:8000`. Другой адрес — `VITE_API_PROXY` в dev или `VITE_API_BASE_URL`, если интерфейс и API на разных хостах. Нужен Node.js 22.12+.

</details>

<details>
<summary><b>Бэкенд без Docker</b></summary>

<br>

```sh
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head && python -m app.corridors.load && python -m app.operations.load
uvicorn app.main:app --port 8000
```

Нужен PostgreSQL с настройками из `.env.example`. Загрузки идемпотентны: повтор обновляет те же записи и не трогает расчёты и сценарии.

</details>

<br>

## Демо за две минуты

1. Откройте [демо](http://84.201.156.226/app) и выберите **NH-014** — дизельное топливо для котельных Батагая, статус «Риск задержки».
2. **Прогноз** — глубина на баре Яны против порога 300 см: осадка 290 плюс запас 10.
3. **Варианты** — выберите манёвр, раскройте «Подробнее» и нажмите **«Сохранить сценарий»**.
4. Сдвиньте дату на шкале внизу и пересчитайте: карта, список и карточка получат один и тот же срез.

<details>
<summary><b>Результат расчёта для NH-014 на 05.08.2026</b></summary>

<br>

| Вариант | Тонн к сроку 28.08 | Завершение | Стоимость, млн ₽ |
|---|---:|---|---:|
| Исходный план | 0 | проход невозможен | неизвестна |
| Ранняя отправка 06.08 | 3 200 | 15.08 | 11,5 |
| Недогруз до 2 740 т + лихтеры | 3 200 | 28.08 | 26,4 |
| Весь груз лихтерами, 3 рейса | 0 | 02.09 | 30,8 |
| Перенос выхода на 30.08 | 0 | 08.09 | 39,1 |


Ещё две показательные поставки: **NH-021** — выполнимой альтернативы нет, **NH-025** — недостаточно данных.

</details>

<br>

## Под капотом

<img src="docs/readme/stack.png" alt="React, TypeScript, Vite, Leaflet, Python, FastAPI, PostgreSQL, CatBoost, Docker Compose, GitHub Actions" width="100%">

<br>

```text
backend/app/corridors/    справочник коридора из открытых документов
backend/app/operations/   поставки, прогноз, расчётный модуль, сценарии
frontend/src/pages/       лендинг и рабочее место
frontend/src/map/         карта на Leaflet
research/                 исследования кейса и ML-эксперимент
deploy/                   первый запуск на сервере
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
| GET | `/risk/forecast?point_id=&as_of=` · `/risk/timeline` | Модель маловодья: вероятность на 14 / 30 сут, уровень, факторы |
| GET | `/ice/forecast?point_id=&as_of=` · `/ice/timeline` | Модель ледостава (при `ICE_EXPERIMENT_ENABLED=true`) |
| GET | `/window/forecast?point_id=&as_of=` · `/window/timeline` · `/window/model` | Агрегатор окна: `p_окно = 1 − (1 − p_вода)(1 − p_лёд)`, уровень и причина. При выключенном флаге — модель воды без изменений |
| GET | `/health` | Проверка API и базы |


Срез `as_of` — 06:00 по Якутску.

</details>

<details>
<summary><b>Деплой</b></summary>

<br>

Каждый пуш в `develop` выкладывается на сервер через [GitHub Actions](.github/workflows/deploy.yml): код уходит по SSH, контейнеры пересобираются, проверяется `/health`. Нужны секреты `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`. Первый запуск на сервере — в [`deploy/README.md`](deploy/README.md).

</details>

<details>
<summary><b>Допущения демо и что нужно для реальной проверки</b></summary>

<br>

Придумано командой и помечено `assumption: true`: поставки, события, суда, вместимость, зависимость осадки от загрузки, скорости и ставки; тарифы зимника, авиации и перевалки; синтетические ряды глубины. Линии рек — Natural Earth 10m, на крупном масштабе они могут отходить от русла на подложке.

Для ретроспективной проверки нужны суточные уровни гидропостов Яны и Лены, рейсы и отметки судов (ЛОРП, АИС), фактические осадки и загрузка, тарифы перевозчиков и план-факт завоза по получателям.

</details>

<details>
<summary><b>Проверки</b></summary>

<br>

```sh
cd backend && pytest              # тесты расчёта и интеграционные на PostgreSQL
npm --prefix frontend run check   # типы, ESLint, форматирование, сборка
```

</details>

<br>

## Команда NaN-stop

<img src="docs/readme/team.png" alt="Мария Бурцева, Егор Демидов, Давид Петросян, Константин Меняев" width="100%">

<div align="center">

<br>

<a href="http://84.201.156.226/app"><img src="docs/readme/btn-demo.png" alt="Открыть Northway" height="92"></a>

<sub>Кейс-чемпионат МАИ · кейс «Северный завоз» от Т1</sub>

</div>
