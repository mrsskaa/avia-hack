import type {
  ForecastPoint,
  MapNode,
  Segment,
  Shipment,
  Variant,
} from '@/types/northay'

/**
 * Демонстрационный набор данных Northay.
 * Бассейн Яны (Якутия), навигация 2026 года. Схема, координаты, объёмы,
 * даты и стоимости — синтетические и служат только для показа интерфейса.
 */

export const DEMO = {
  territory: 'Бассейн Яны, Якутия',
  season: 'Навигация 2026',
  analysisDate: '2026-08-05',
  dataNote: 'Демонстрационные синтетические данные',
  hydroUpdated: '05.08.2026, 06:00',
} as const

export const NODES: MapNode[] = [
  {
    id: 'yakutsk',
    name: 'Якутск',
    kind: 'origin',
    x: 560,
    y: 585,
    label: 'left',
  },
  {
    id: 'zhigansk',
    name: 'Жиганск',
    kind: 'port',
    x: 455,
    y: 360,
    label: 'left',
  },
  { id: 'tiksi', name: 'Тикси', kind: 'port', x: 360, y: 110, label: 'left' },
  {
    id: 'nizhneyansk',
    name: 'Нижнеянск',
    kind: 'transfer',
    x: 640,
    y: 95,
    label: 'top',
  },
  {
    id: 'ustkuyga',
    name: 'Усть-Куйга',
    kind: 'transfer',
    x: 665,
    y: 245,
    label: 'left',
  },
  {
    id: 'batagay',
    name: 'Батагай',
    kind: 'destination',
    x: 650,
    y: 405,
    label: 'right',
  },
  {
    id: 'verkhoyansk',
    name: 'Верхоянск',
    kind: 'destination',
    x: 600,
    y: 470,
    label: 'left',
  },
  {
    id: 'deputatsky',
    name: 'Депутатский',
    kind: 'destination',
    x: 815,
    y: 215,
    label: 'right',
  },
]

/** Проблемный перекат на участке Нижнеянск — Усть-Куйга (условная точка). */
export const SHOAL = { x: 652, y: 168, name: 'Перекат, участок 1 (условно)' }

export const SEGMENTS: Segment[] = [
  {
    id: 'lena',
    from: 'yakutsk',
    to: 'tiksi',
    mode: 'river',
    name: 'Лена: Якутск — Тикси',
    path: 'M560 585 C 520 520, 470 440, 455 360 S 380 190, 360 110',
  },
  {
    id: 'sea',
    from: 'tiksi',
    to: 'nizhneyansk',
    mode: 'sea',
    name: 'Море Лаптевых: Тикси — Нижнеянск',
    path: 'M360 110 C 430 52, 560 50, 640 95',
  },
  {
    id: 'yana1',
    from: 'nizhneyansk',
    to: 'ustkuyga',
    mode: 'river',
    name: 'Яна: Нижнеянск — Усть-Куйга',
    path: 'M640 95 C 662 140, 642 200, 665 245',
  },
  {
    id: 'yana1_lighter',
    from: 'nizhneyansk',
    to: 'ustkuyga',
    mode: 'lighter',
    name: 'Яна: лихтеровка Нижнеянск — Усть-Куйга',
    path: 'M640 95 C 690 138, 676 204, 665 245',
  },
  {
    id: 'yana2',
    from: 'ustkuyga',
    to: 'batagay',
    mode: 'river',
    name: 'Яна: Усть-Куйга — Батагай',
    path: 'M665 245 C 692 300, 638 350, 650 405',
  },
  {
    id: 'yana3',
    from: 'batagay',
    to: 'verkhoyansk',
    mode: 'river',
    name: 'Яна: Батагай — Верхоянск',
    path: 'M650 405 C 656 440, 622 452, 600 470',
  },
  {
    id: 'wr_dep',
    from: 'ustkuyga',
    to: 'deputatsky',
    mode: 'winter_road',
    name: 'Зимник: Усть-Куйга — Депутатский',
    path: 'M665 245 C 720 252, 770 222, 815 215',
  },
  {
    id: 'wr_bat',
    from: 'yakutsk',
    to: 'batagay',
    mode: 'winter_road',
    name: 'Автозимник: Якутск — Батагай',
    path: 'M560 585 C 660 548, 720 470, 650 405',
  },
  {
    id: 'air_bat',
    from: 'yakutsk',
    to: 'batagay',
    mode: 'air',
    name: 'Авиа: Якутск — Батагай',
    path: 'M560 585 Q 548 470 650 405',
  },
]

export const SHIPMENTS: Shipment[] = [
  {
    id: 'NH-014',
    cargo: 'Дизельное топливо для котельных и ДЭС',
    group: 'Топливо',
    category: 1,
    volume: 3200,
    originId: 'yakutsk',
    destinationId: 'batagay',
    segments: ['lena', 'sea', 'yana1', 'yana2'],
    transport: 'river',
    vessel: 'Танкер типа «Ленанефть», осадка в грузу 290 см',
    plannedDate: '2026-08-28',
    forecast: {
      date: null,
      note: 'После 14.08 проход переката в грузу маловероятен',
    },
    status: 'risk',
    riskReason:
      'Прогноз глубины на перекате участка Нижнеянск — Усть-Куйга опускается ниже осадки танкера в грузу (290 см) около 14.08. По плану судно подходит к перекату 22.08.',
    problemSegmentId: 'yana1',
    position: { x: 360, y: 110 },
    dataUpdated: '05.08.2026, 06:00',
    stages: [
      { label: 'Отправление', place: 'Якутск', date: '22.07', state: 'done' },
      { label: 'Перевалка', place: 'Тикси', date: '03.08', state: 'current' },
      {
        label: 'Морской участок',
        place: 'Тикси — Нижнеянск',
        date: '18.08',
        state: 'planned',
      },
      {
        label: 'Перекат',
        place: 'Нижнеянск — Усть-Куйга',
        date: '22.08',
        state: 'risk',
      },
      {
        label: 'Доставка и приёмка',
        place: 'Батагай',
        date: '28.08',
        state: 'planned',
      },
    ],
    stockNote:
      'Запаса в Батагае хватит примерно до конца января 2027 года (допущение для демо: расход по нормативу, оценка на 05.08.2026).',
  },
  {
    id: 'NH-011',
    cargo: 'Стройматериалы',
    group: 'Стройматериалы',
    category: 3,
    volume: 860,
    originId: 'yakutsk',
    destinationId: 'ustkuyga',
    segments: ['lena', 'sea', 'yana1'],
    transport: 'river',
    vessel: 'Сухогруз «Ленский-1» с буксиром, осадка 240 см',
    plannedDate: '2026-08-12',
    forecast: { date: '2026-08-15', note: 'Окно прохода сужается' },
    status: 'risk',
    riskReason:
      'Запас глубины на перекате к 12.08 — около 15 см (синтетический прогноз). Рейс использует буксир, который нужен для топливной поставки NH-014.',
    problemSegmentId: 'yana1',
    position: { x: 520, y: 66 },
    dataUpdated: '05.08.2026, 06:00',
    stages: [
      { label: 'Отправление', place: 'Якутск', date: '20.07', state: 'done' },
      { label: 'Перевалка', place: 'Тикси', date: '01.08', state: 'done' },
      {
        label: 'Морской участок',
        place: 'Тикси — Нижнеянск',
        date: '06.08',
        state: 'current',
      },
      {
        label: 'Перекат',
        place: 'Нижнеянск — Усть-Куйга',
        date: '10.08',
        state: 'risk',
      },
      {
        label: 'Доставка и приёмка',
        place: 'Усть-Куйга',
        date: '12.08',
        state: 'planned',
      },
    ],
  },
  {
    id: 'NH-021',
    cargo: 'Уголь для котельных',
    group: 'Уголь',
    category: 1,
    volume: 5400,
    originId: 'yakutsk',
    destinationId: 'deputatsky',
    segments: ['lena', 'sea', 'yana1', 'wr_dep'],
    transport: 'river',
    vessel: 'Баржи с толкачом, осадка порожнём 220 см',
    plannedDate: '2026-09-20',
    forecast: {
      date: '2027-01-20',
      note: 'Остаток — после открытия зимника',
    },
    status: 'delayed',
    riskReason:
      'Порожние суда не прошли перекат на обратном рейсе. До Усть-Куйги доставлено 2 100 т, остаток 3 300 т ждёт перевозки по зимнику.',
    problemSegmentId: 'yana1',
    position: { x: 665, y: 245 },
    dataUpdated: '04.08.2026, 18:00',
    stages: [
      { label: 'Отправление', place: 'Якутск', date: '05.07', state: 'done' },
      { label: 'Перевалка', place: 'Нижнеянск', date: '24.07', state: 'done' },
      {
        label: 'Речной участок',
        place: 'Нижнеянск — Усть-Куйга',
        date: '30.07',
        state: 'risk',
      },
      {
        label: 'Зимник',
        place: 'Усть-Куйга — Депутатский',
        date: 'янв. 2027',
        state: 'planned',
      },
      {
        label: 'Приёмка',
        place: 'Депутатский',
        date: '20.01.2027',
        state: 'planned',
      },
    ],
  },
  {
    id: 'NH-007',
    cargo: 'Продукты длительного хранения',
    group: 'Продукты',
    category: 1,
    volume: 420,
    originId: 'yakutsk',
    destinationId: 'verkhoyansk',
    segments: ['lena', 'sea', 'yana1', 'yana2', 'yana3'],
    transport: 'river',
    vessel: 'Теплоход-площадка, осадка 160 см',
    plannedDate: '2026-08-09',
    forecast: { date: '2026-08-08', note: 'Идёт с опережением' },
    status: 'on_track',
    position: { x: 662, y: 330 },
    dataUpdated: '05.08.2026, 06:00',
    stages: [
      { label: 'Отправление', place: 'Якутск', date: '15.07', state: 'done' },
      { label: 'Перевалка', place: 'Тикси', date: '25.07', state: 'done' },
      {
        label: 'Речной участок',
        place: 'Усть-Куйга — Батагай',
        date: '05.08',
        state: 'current',
      },
      {
        label: 'Доставка и приёмка',
        place: 'Верхоянск',
        date: '08.08',
        state: 'planned',
      },
    ],
  },
  {
    id: 'NH-031',
    cargo: 'Лекарственные препараты',
    group: 'Медикаменты',
    category: 1,
    volume: 18,
    originId: 'yakutsk',
    destinationId: 'batagay',
    segments: ['air_bat'],
    transport: 'air',
    vessel: 'Грузовой рейс Ан-26 (плановый)',
    plannedDate: '2026-08-07',
    forecast: { date: '2026-08-07', note: 'По расписанию' },
    status: 'on_track',
    dataUpdated: '05.08.2026, 06:00',
    stages: [
      {
        label: 'Формирование груза',
        place: 'Якутск',
        date: '05.08',
        state: 'current',
      },
      {
        label: 'Рейс',
        place: 'Якутск — Батагай',
        date: '07.08',
        state: 'planned',
      },
      { label: 'Приёмка', place: 'Батагай', date: '07.08', state: 'planned' },
    ],
  },
  {
    id: 'NH-003',
    cargo: 'Бензин АИ-92',
    group: 'Топливо',
    category: 1,
    volume: 640,
    originId: 'yakutsk',
    destinationId: 'nizhneyansk',
    segments: ['lena', 'sea'],
    transport: 'sea',
    vessel: 'Танкер-площадка',
    plannedDate: '2026-07-30',
    forecast: { date: '2026-07-29', note: 'Доставлено' },
    status: 'delivered',
    dataUpdated: '29.07.2026, 14:00',
    stages: [
      { label: 'Отправление', place: 'Якутск', date: '10.07', state: 'done' },
      { label: 'Перевалка', place: 'Тикси', date: '21.07', state: 'done' },
      {
        label: 'Доставка и приёмка',
        place: 'Нижнеянск',
        date: '29.07',
        state: 'done',
      },
    ],
  },
  {
    id: 'NH-019',
    cargo: 'Дизельное топливо',
    group: 'Топливо',
    category: 1,
    volume: 1100,
    originId: 'yakutsk',
    destinationId: 'ustkuyga',
    segments: ['lena', 'sea', 'yana1'],
    transport: 'river',
    vessel: 'Танкер, осадка в грузу 250 см',
    plannedDate: '2026-08-03',
    forecast: { date: '2026-08-02', note: 'Доставлено' },
    status: 'delivered',
    dataUpdated: '02.08.2026, 11:00',
    stages: [
      { label: 'Отправление', place: 'Якутск', date: '12.07', state: 'done' },
      { label: 'Перевалка', place: 'Тикси', date: '24.07', state: 'done' },
      {
        label: 'Доставка и приёмка',
        place: 'Усть-Куйга',
        date: '02.08',
        state: 'done',
      },
    ],
  },
  {
    id: 'NH-025',
    cargo: 'Продукты и товары первой необходимости',
    group: 'Продукты',
    category: 2,
    volume: 210,
    originId: 'yakutsk',
    destinationId: 'deputatsky',
    segments: ['lena', 'sea', 'yana1', 'wr_dep'],
    transport: 'river',
    vessel: 'Нет данных о судне',
    plannedDate: '2026-09-05',
    forecast: { date: null, note: 'Нельзя оценить: нет отметок 9 дней' },
    status: 'no_data',
    dataUpdated: '27.07.2026, 09:00',
    stages: [
      { label: 'Отправление', place: 'Якутск', date: '24.07', state: 'done' },
      {
        label: 'Перевалка',
        place: 'Тикси',
        date: 'нет данных',
        state: 'planned',
      },
      {
        label: 'Доставка и приёмка',
        place: 'Депутатский',
        date: '05.09',
        state: 'planned',
      },
    ],
  },
]

export const VARIANTS: Variant[] = [
  {
    id: 'v-base',
    shipmentId: 'NH-014',
    kind: 'base',
    title: 'Исходный план',
    summary: 'Танкер в полном грузу выходит из Тикси 18.08',
    transport: 'Танкер «Ленанефть»',
    modes: ['river', 'sea'],
    volume: '3 200 т одним рейсом',
    departure: '18.08',
    delivery: 'Под угрозой',
    deliverySortKey: '9999',
    costMln: 96.4,
    segments: ['lena', 'sea', 'yana1', 'yana2'],
    why: 'План утверждён до начала навигации, условия маловодья в нём не учтены.',
    resources: 'Без изменений',
    constraints: [
      'К 22.08 прогнозная глубина на перекате ниже осадки в грузу (290 см)',
      'Если проход не состоится, груз будет ждать зимника. Затраты на это не рассчитаны',
    ],
    affects: [],
    tags: [],
    waterDelivered: 0,
  },
  {
    id: 'v-early',
    shipmentId: 'NH-014',
    kind: 'alt',
    title: 'Ранняя отправка',
    summary: 'Выход из Тикси 06.08, перекат 09.08',
    transport: 'Танкер «Ленанефть» + буксир с рейса NH-011',
    modes: ['river', 'sea'],
    volume: '3 200 т одним рейсом',
    departure: '06.08',
    delivery: '14.08',
    deliverySortKey: '2026-08-14',
    costMln: 98.9,
    segments: ['lena', 'sea', 'yana1', 'yana2'],
    why: 'Танкер проходит перекат 09.08, пока прогнозная глубина выше осадки в грузу: запас около 10 см.',
    resources: 'Буксир с рейса NH-011, ускоренная перевалка в Тикси',
    constraints: [
      'Узкое окно: запас глубины 09.08 около 10 см, неопределённость прогноза ±8 см',
      'Поставка NH-011 (стройматериалы, 3-я категория) сдвигается на 9 дней',
    ],
    affects: [{ shipmentId: 'NH-011', change: '+9 дней, до 24.08' }],
    tags: ['Наиболее ранняя доставка', 'Минимальная стоимость'],
    waterDelivered: 3200,
  },
  {
    id: 'v-lighter',
    shipmentId: 'NH-014',
    kind: 'alt',
    title: 'Недогруз и лихтеровка',
    summary: 'Танкер с осадкой 220 см и 2 лихтера на перевалке в Нижнеянске',
    transport: 'Танкер + 2 мелкосидящих лихтера',
    modes: ['sea', 'lighter', 'river'],
    volume: '2 100 т танкером + 1 100 т лихтерами',
    departure: '18.08',
    delivery: '24.08',
    deliverySortKey: '2026-08-24',
    costMln: 109.7,
    segments: ['lena', 'sea', 'yana1_lighter', 'yana2'],
    why: 'При осадке 220 см танкер проходит перекат до середины сентября. Остаток перегружается на лихтеры.',
    resources: '2 лихтера и плавкран в Нижнеянске на 3 дня',
    constraints: [
      'Нужно подтвердить наличие лихтеров у перевозчика',
      'Перевалка зависит от погоды и сгонно-нагонных колебаний',
    ],
    affects: [],
    tags: [],
    waterDelivered: 3200,
  },
  {
    id: 'v-winter',
    shipmentId: 'NH-014',
    kind: 'alt',
    title: 'Вода + зимник',
    summary: '1 900 т ранним рейсом, 1 300 т по зимнику с января',
    transport: 'Танкер (недогруз) + автоцистерны',
    modes: ['river', 'sea', 'winter_road'],
    volume: '1 900 т водой + 1 300 т зимником',
    departure: '06.08 / янв.',
    delivery: '25.01.2027',
    deliverySortKey: '2027-01-25',
    costMln: 104.2,
    segments: ['lena', 'sea', 'yana1', 'yana2', 'wr_bat'],
    why: 'Не занимает буксир NH-011, а часть топлива доходит до морозов.',
    resources: '≈ 40 рейсов автоцистерн по зимнику',
    constraints: [
      'Зимник открывается не раньше середины декабря',
      'Нужно подтвердить запасы в Батагае до конца января (допущение)',
    ],
    affects: [],
    tags: [],
    waterDelivered: 1900,
  },
  {
    id: 'v11-base',
    shipmentId: 'NH-011',
    kind: 'base',
    title: 'Исходный план',
    summary: 'Проход переката 10.08',
    transport: 'Сухогруз «Ленский-1» с буксиром',
    modes: ['river', 'sea'],
    volume: '860 т',
    departure: '06.08',
    delivery: '15.08',
    deliverySortKey: '2026-08-15',
    costMln: 14.1,
    segments: ['lena', 'sea', 'yana1'],
    why: 'Рейс идёт по графику, запас глубины небольшой.',
    resources: 'Без изменений',
    constraints: ['Запас глубины около 15 см на 10.08'],
    affects: [],
    tags: [],
    waterDelivered: 860,
  },
  {
    id: 'v11-wait',
    shipmentId: 'NH-011',
    kind: 'alt',
    title: 'Пропустить топливо вперёд',
    summary: 'Буксир сначала ведёт танкер NH-014',
    transport: 'Сухогруз «Ленский-1» с буксиром',
    modes: ['river', 'sea', 'lighter'],
    volume: '860 т, частичная лихтеровка',
    departure: '18.08',
    delivery: '24.08',
    deliverySortKey: '2026-08-24',
    costMln: 15.6,
    segments: ['lena', 'sea', 'yana1_lighter'],
    why: 'Приоритет за грузом 1-й категории. Стройматериалы ждут буксир и проходят перекат с недогрузом.',
    resources: '1 лихтер в Нижнеянске',
    constraints: ['Задержка 9 дней для груза 3-й категории'],
    affects: [],
    tags: [],
    waterDelivered: 860,
  },
]

/** Варианты для поставки без выполнимых альтернатив в эту навигацию. */
export const NO_ALTERNATIVE: Record<string, string> = {
  'NH-021':
    'В текущую навигацию выполнимой альтернативы нет: перекат закрыт даже для порожних судов, а авиадоставка 3 300 т угля нереалистична. Остаётся зимник. Проверьте запасы угля в Депутатском и график открытия зимника.',
}

function addDays(iso: string, days: number): string {
  const d = new Date(`${iso}T00:00:00Z`)
  d.setUTCDate(d.getUTCDate() + days)
  return d.toISOString().slice(0, 10)
}

/**
 * Синтетический ряд доступной глубины судового хода на перекате (см).
 * Наблюдения — до даты анализа, далее прогноз с диапазоном неопределённости.
 */
function buildForecast(): ForecastPoint[] {
  const start = '2026-07-15'
  const analysisDay = 21
  const points: ForecastPoint[] = []
  for (let d = 0; d <= 77; d += 1) {
    const trend = 348 - 1.7 * d - 0.008 * d * d
    const date = addDays(start, d)
    if (d <= analysisDay) {
      const observed = Math.round(trend + 3 * Math.sin(d * 1.3))
      points.push({
        date,
        observed,
        forecast: d === analysisDay ? observed : null,
        low: d === analysisDay ? observed : null,
        high: d === analysisDay ? observed : null,
      })
    } else {
      const spread = 4 + 0.9 * (d - analysisDay)
      points.push({
        date,
        observed: null,
        forecast: Math.round(trend),
        low: Math.round(trend - spread),
        high: Math.round(trend + spread),
      })
    }
  }
  return points
}

export const FORECAST: ForecastPoint[] = buildForecast()

export const THRESHOLDS = [
  { value: 290, label: 'Осадка в грузу, 290 см' },
  { value: 220, label: 'Осадка порожнём / с недогрузом, 220 см' },
]
