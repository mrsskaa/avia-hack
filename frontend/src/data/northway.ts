import type { IconName } from '@/components/Icon'

/** ID узла сети: в демо — ключи ниже, из API — id узлов коридора */
export type NodeId = string
export type NodeKind = 'org' | 'port' | 'tr' | 'dest'
/** ID плеча маршрута: в демо — ключи ниже, из API — id плеч коридора */
export type SegKey = string
export type Status = 'delayed' | 'risk' | 'no_data' | 'on_track' | 'delivered'
export type Tone = 'bad' | 'warn' | 'none' | 'ok' | 'done'
export type LatLng = [number, number]
export type StageKind = '' | 'done' | 'now' | 'risk'

export interface Shipment {
  id: string
  cargo: string
  g: string
  cat: number
  v: number
  to: NodeId
  seg: SegKey[]
  tr: string
  mode: string
  plan: string
  fc: string
  st: Status
  pos?: [number, number]
  prob?: SegKey
  win?: string
  reason?: string
  stages: [string, string, StageKind][]
  upd: string
  /** Название пункта назначения (из API) */
  toName?: string
  /** Положение груза на карте */
  gpos?: LatLng
  /** Срок доставки ISO и окно прохода (из API) */
  due?: string
  windowCloses?: string | null
  completion?: string | null
  note?: string
}

export interface Variant {
  id: string
  t: string
  s: string
  d: string
  /** Стоимость, млн ₽; null — неизвестна */
  c: number | null
  vol: string
  seg: SegKey[]
  base?: boolean
  tags?: string[]
  why: string
  res: string
  lim: string[]
  aff?: string
  water: number
  /** Тонн к плановому сроку (из API) */
  byDue?: number
  completion?: string | null
  delay?: number | null
}

export interface DepthPoint {
  d: number
  v: number
  lo: number
  hi: number
}

export const N: Record<NodeId, { n: string; k: NodeKind }> = {
  yakutsk: { n: 'Якутск', k: 'org' },
  zhigansk: { n: 'Жиганск', k: 'port' },
  tiksi: { n: 'Тикси', k: 'port' },
  nizhneyansk: { n: 'Нижнеянск', k: 'tr' },
  ustkuyga: { n: 'Усть-Куйга', k: 'tr' },
  batagay: { n: 'Батагай', k: 'dest' },
  verkhoyansk: { n: 'Верхоянск', k: 'dest' },
  deputatsky: { n: 'Депутатский', k: 'dest' },
}
export const ST: Record<Status, [string, Tone, IconName]> = {
  delayed: ['Задерживается', 'bad', 'clock'],
  risk: ['Риск задержки', 'warn', 'alert'],
  no_data: ['Недостаточно данных', 'none', 'cloud'],
  on_track: ['По плану', 'ok', 'check'],
  delivered: ['Доставлено', 'done', 'check'],
}
export const SH: Shipment[] = [
  {
    id: 'NH-014',
    cargo: 'Дизельное топливо для котельных',
    g: 'Топливо',
    cat: 1,
    v: 3200,
    to: 'batagay',
    seg: ['lena', 'sea', 'yana1', 'yana2'],
    tr: 'Танкер «Ленанефть»',
    mode: 'Река',
    plan: '28.08',
    fc: 'под угрозой',
    st: 'risk',
    pos: [360, 110],
    prob: 'yana1',
    win: 'окно закроется через 9 дн.',
    reason:
      'Прогнозная глубина на перекате опустится ниже осадки танкера в грузу (290 см) около 14.08. По плану судно подходит к перекату 22.08.',
    stages: [
      ['Отправление', 'Якутск · 22.07', 'done'],
      ['Перевалка', 'Тикси · 03.08', 'now'],
      ['Морской участок', 'Тикси — Нижнеянск · 18.08', ''],
      ['Перекат', 'Нижнеянск — Усть-Куйга · 22.08', 'risk'],
      ['Доставка и приёмка', 'Батагай · 28.08', ''],
    ],
    upd: '05.08, 06:00',
  },
  {
    id: 'NH-011',
    cargo: 'Стройматериалы',
    g: 'Стройматериалы',
    cat: 3,
    v: 860,
    to: 'ustkuyga',
    seg: ['lena', 'sea', 'yana1'],
    tr: 'Сухогруз «Ленский-1»',
    mode: 'Река',
    plan: '12.08',
    fc: '15.08',
    st: 'risk',
    pos: [520, 66],
    prob: 'yana1',
    win: 'запас глубины ≈15 см',
    reason:
      'Запас глубины на перекате к 10.08 около 15 см. Рейс использует буксир, который нужен топливной поставке NH-014.',
    stages: [
      ['Отправление', 'Якутск · 20.07', 'done'],
      ['Перевалка', 'Тикси · 01.08', 'done'],
      ['Морской участок', 'в пути · 06.08', 'now'],
      ['Перекат', '10.08', 'risk'],
      ['Приёмка', 'Усть-Куйга · 12.08', ''],
    ],
    upd: '05.08, 06:00',
  },
  {
    id: 'NH-021',
    cargo: 'Уголь для котельных',
    g: 'Уголь',
    cat: 1,
    v: 5400,
    to: 'deputatsky',
    seg: ['lena', 'sea', 'yana1', 'wrDep'],
    tr: 'Баржи с толкачом',
    mode: 'Река',
    plan: '20.09',
    fc: '20.01.2027',
    st: 'delayed',
    pos: [665, 245],
    prob: 'yana1',
    reason:
      'Порожние суда не прошли перекат на обратном рейсе. До Усть-Куйги доставлено 2 100 т, остаток 3 300 т ждёт зимника.',
    stages: [
      ['Отправление', 'Якутск · 05.07', 'done'],
      ['Перевалка', 'Нижнеянск · 24.07', 'done'],
      ['Речной участок', 'остановлен · 30.07', 'risk'],
      ['Зимник', 'Усть-Куйга — Депутатский · янв.', ''],
      ['Приёмка', 'Депутатский · 20.01.2027', ''],
    ],
    upd: '04.08, 18:00',
  },
  {
    id: 'NH-025',
    cargo: 'Продукты и товары первой необходимости',
    g: 'Продукты',
    cat: 2,
    v: 210,
    to: 'deputatsky',
    seg: ['lena', 'sea', 'yana1', 'wrDep'],
    tr: 'Нет данных о судне',
    mode: 'Река',
    plan: '05.09',
    fc: 'нельзя оценить',
    st: 'no_data',
    reason: '',
    stages: [
      ['Отправление', 'Якутск · 24.07', 'done'],
      ['Перевалка', 'Тикси · нет данных', ''],
      ['Приёмка', 'Депутатский · 05.09', ''],
    ],
    upd: '27.07, 09:00',
  },
  {
    id: 'NH-007',
    cargo: 'Продукты длительного хранения',
    g: 'Продукты',
    cat: 1,
    v: 420,
    to: 'verkhoyansk',
    seg: ['lena', 'sea', 'yana1', 'yana2', 'yana3'],
    tr: 'Теплоход-площадка, осадка 160 см',
    mode: 'Река',
    plan: '09.08',
    fc: '08.08',
    st: 'on_track',
    pos: [662, 330],
    stages: [
      ['Отправление', 'Якутск · 15.07', 'done'],
      ['Перевалка', 'Тикси · 25.07', 'done'],
      ['Речной участок', 'Усть-Куйга — Батагай · 05.08', 'now'],
      ['Приёмка', 'Верхоянск · 08.08', ''],
    ],
    upd: '05.08, 06:00',
  },
  {
    id: 'NH-031',
    cargo: 'Лекарственные препараты',
    g: 'Медикаменты',
    cat: 1,
    v: 18,
    to: 'batagay',
    seg: ['air'],
    tr: 'Грузовой рейс Ан-26',
    mode: 'Авиа',
    plan: '07.08',
    fc: '07.08',
    st: 'on_track',
    stages: [
      ['Формирование', 'Якутск · 05.08', 'now'],
      ['Рейс', 'Якутск — Батагай · 07.08', ''],
      ['Приёмка', 'Батагай · 07.08', ''],
    ],
    upd: '05.08, 06:00',
  },
  {
    id: 'NH-019',
    cargo: 'Дизельное топливо',
    g: 'Топливо',
    cat: 1,
    v: 1100,
    to: 'ustkuyga',
    seg: ['lena', 'sea', 'yana1'],
    tr: 'Танкер, осадка 250 см',
    mode: 'Река',
    plan: '03.08',
    fc: '02.08',
    st: 'delivered',
    stages: [
      ['Отправление', 'Якутск · 12.07', 'done'],
      ['Перевалка', 'Тикси · 24.07', 'done'],
      ['Приёмка', 'Усть-Куйга · 02.08', 'done'],
    ],
    upd: '02.08, 11:00',
  },
  {
    id: 'NH-003',
    cargo: 'Бензин АИ-92',
    g: 'Топливо',
    cat: 1,
    v: 640,
    to: 'nizhneyansk',
    seg: ['lena', 'sea'],
    tr: 'Танкер-площадка',
    mode: 'Море',
    plan: '30.07',
    fc: '29.07',
    st: 'delivered',
    stages: [
      ['Отправление', 'Якутск · 10.07', 'done'],
      ['Перевалка', 'Тикси · 21.07', 'done'],
      ['Приёмка', 'Нижнеянск · 29.07', 'done'],
    ],
    upd: '29.07, 14:00',
  },
]
export const VARS: Record<string, Variant[]> = {
  'NH-014': [
    {
      id: 'base',
      t: 'Исходный план',
      s: 'Танкер в полном грузу выходит из Тикси 18.08',
      d: 'Под угрозой',
      c: 96.4,
      vol: '3 200 т одним рейсом',
      seg: ['lena', 'sea', 'yana1', 'yana2'],
      base: true,
      why: 'План утверждён до навигации, маловодье в нём не учтено.',
      res: 'Без изменений',
      lim: [
        'К 22.08 глубина ниже осадки в грузу',
        'Если проход не состоится — зимник; затраты не рассчитаны',
      ],
      water: 0,
    },
    {
      id: 'early',
      t: 'Ранняя отправка',
      s: 'Выход из Тикси 06.08, проход переката 09.08',
      d: '14.08',
      c: 98.9,
      vol: '3 200 т одним рейсом',
      seg: ['lena', 'sea', 'yana1', 'yana2'],
      tags: ['Самая ранняя', 'Дешевле других'],
      why: 'Танкер проходит перекат, пока прогнозная глубина выше осадки: запас около 10 см.',
      res: 'Буксир с рейса NH-011, ускоренная перевалка в Тикси',
      lim: ['Узкое окно: запас ~10 см при неопределённости ±8 см'],
      aff: 'NH-011 (стройматериалы, 3-я категория) сдвигается на 9 дней',
      water: 3200,
    },
    {
      id: 'lighter',
      t: 'Недогруз и лихтеровка',
      s: 'Танкер с осадкой 220 см + 2 лихтера в Нижнеянске',
      d: '24.08',
      c: 109.7,
      vol: '2 100 т танкером + 1 100 т лихтерами',
      seg: ['lena', 'sea', 'yana1L', 'yana2'],
      why: 'С осадкой 220 см танкер проходит перекат до середины сентября, остаток перегружается на мелкосидящие лихтеры.',
      res: '2 лихтера и плавкран в Нижнеянске на 3 дня',
      lim: [
        'Нужно подтвердить лихтеры у перевозчика',
        'Перевалка зависит от погоды',
      ],
      water: 3200,
    },
    {
      id: 'winter',
      t: 'Вода + зимник',
      s: '1 900 т ранним рейсом, 1 300 т автозимником',
      d: '25.01.2027',
      c: 104.2,
      vol: '1 900 т водой + 1 300 т зимником',
      seg: ['lena', 'sea', 'yana1', 'yana2', 'wrBat'],
      why: 'Не забирает буксир у NH-011, часть топлива приходит до морозов.',
      res: '≈40 рейсов автоцистерн',
      lim: [
        'Зимник — не раньше середины декабря',
        'Нужно подтвердить запасы Батагая до конца января',
      ],
      water: 1900,
    },
  ],
  'NH-011': [
    {
      id: 'base',
      t: 'Исходный план',
      s: 'Проход переката 10.08',
      d: '15.08',
      c: 14.1,
      vol: '860 т',
      seg: ['lena', 'sea', 'yana1'],
      base: true,
      why: 'Рейс идёт по графику с малым запасом глубины.',
      res: 'Без изменений',
      lim: ['Запас глубины ~15 см'],
      water: 860,
    },
    {
      id: 'wait',
      t: 'Пропустить топливо вперёд',
      s: 'Буксир сначала ведёт танкер NH-014',
      d: '24.08',
      c: 15.6,
      vol: '860 т, частичная лихтеровка',
      seg: ['lena', 'sea', 'yana1L'],
      why: 'Приоритет у груза 1-й категории.',
      res: '1 лихтер в Нижнеянске',
      lim: ['Задержка 9 дней для груза 3-й категории'],
      water: 860,
    },
  ],
}
export const NOALT: Record<string, string> = {
  'NH-021':
    'Перекат закрыт даже для порожних судов, а авиадоставка 3 300 т угля нереалистична. Остаётся зимник: проверьте запасы угля в Депутатском и дату открытия зимника.',
}

/** Ряд глубины на перекате (синтетический) */
export const DEPTH: DepthPoint[] = []
for (let d = 0; d <= 77; d++) {
  const tr = 348 - 1.7 * d - 0.008 * d * d
  const sp = d > 21 ? 4 + 0.9 * (d - 21) : 0
  DEPTH.push({
    d,
    v: Math.round(d <= 21 ? tr + 3 * Math.sin(d * 1.3) : tr),
    lo: tr - sp,
    hi: tr + sp,
  })
}
export const dateOf = (d: number): string => {
  const t = new Date(Date.UTC(2026, 6, 15 + d))
  return (
    String(t.getUTCDate()).padStart(2, '0') +
    '.' +
    String(t.getUTCMonth() + 1).padStart(2, '0')
  )
}

export const G: Record<NodeId, LatLng> = {
  yakutsk: [62.03, 129.73],
  zhigansk: [66.77, 123.37],
  tiksi: [71.64, 128.87],
  nizhneyansk: [71.44, 136.07],
  ustkuyga: [70.01, 135.6],
  batagay: [67.65, 134.64],
  verkhoyansk: [67.55, 133.39],
  deputatsky: [69.3, 139.9],
}
export const LBL_LEFT: Record<string, 1 | undefined> = {
  tiksi: 1,
  zhigansk: 1,
  ustkuyga: 1,
  verkhoyansk: 1,
  yakutsk: 1,
}
export const GS: Record<SegKey, LatLng[]> = {
  lena: [
    [62.03, 129.73],
    [62.9, 129.6],
    [63.92, 127.47],
    [64.9, 125.4],
    [65.8, 124.0],
    [66.77, 123.37],
    [67.8, 123.6],
    [68.9, 124.4],
    [69.8, 125.6],
    [70.68, 127.39],
    [71.2, 127.6],
    [71.64, 128.87],
  ],
  sea: [
    [71.64, 128.87],
    [72.05, 130.2],
    [72.1, 132.5],
    [71.85, 134.5],
    [71.6, 135.6],
    [71.44, 136.07],
  ],
  yana1: [
    [71.44, 136.07],
    [71.0, 136.15],
    [70.6, 135.8],
    [70.3, 135.5],
    [70.01, 135.6],
  ],
  yana1L: [
    [71.44, 136.07],
    [71.05, 136.6],
    [70.6, 136.4],
    [70.25, 136.0],
    [70.01, 135.6],
  ],
  yana2: [
    [70.01, 135.6],
    [69.4, 135.25],
    [68.8, 135.0],
    [68.2, 134.6],
    [67.65, 134.64],
  ],
  yana3: [
    [67.65, 134.64],
    [67.62, 134.0],
    [67.55, 133.39],
  ],
  wrDep: [
    [70.01, 135.6],
    [69.8, 137.2],
    [69.5, 138.6],
    [69.3, 139.9],
  ],
  wrBat: [
    [62.03, 129.73],
    [63.0, 131.6],
    [64.4, 133.2],
    [65.7, 134.2],
    [66.8, 134.8],
    [67.65, 134.64],
  ],
  air: [
    [62.03, 129.73],
    [64.9, 131.2],
    [67.65, 134.64],
  ],
}
export const GSHOAL: LatLng = [70.78, 136.0]
export const GPOS: Record<string, LatLng> = {
  'NH-014': [71.64, 128.87],
  'NH-011': [72.05, 131.6],
  'NH-021': [70.01, 135.6],
  'NH-007': [68.8, 135.0],
}
export const BOUNDS_ALL: [LatLng, LatLng] = [
  [61.6, 122.4],
  [72.5, 140.8],
]

export const ORDER: Record<Status, number> = {
  delayed: 0,
  risk: 1,
  no_data: 2,
  on_track: 3,
  delivered: 4,
}
export const GICON: Record<string, IconName> = {
  Топливо: 'drop',
  Уголь: 'layers',
  Продукты: 'box',
  Медикаменты: 'med',
  Стройматериалы: 'crane',
}

SH.forEach((s) => {
  s.gpos = GPOS[s.id]
  s.toName = N[s.to].n
})

/** Геометрия для карты: узлы, плечи и рамка. В демо собирается из констант выше, в рабочем месте — из API. */
export interface MapGeo {
  nodes: Record<
    string,
    { n: string; k: NodeKind; ll: LatLng; left: boolean; show: boolean }
  >
  legs: Record<
    string,
    {
      ll: LatLng[]
      mode: 'river' | 'sea' | 'winter_road' | 'air'
      river: boolean
    }
  >
  bounds: [LatLng, LatLng]
  origin: string
}

const demoMode = (k: string): MapGeo['legs'][string]['mode'] =>
  k === 'air'
    ? 'air'
    : k.startsWith('wr')
      ? 'winter_road'
      : k === 'sea'
        ? 'sea'
        : 'river'

export const DEMO_GEO: MapGeo = {
  nodes: Object.fromEntries(
    Object.entries(G).map(([id, ll]) => [
      id,
      { n: N[id].n, k: N[id].k, ll, left: Boolean(LBL_LEFT[id]), show: true },
    ]),
  ),
  legs: Object.fromEntries(
    Object.entries(GS).map(([k, ll]) => [
      k,
      {
        ll,
        mode: demoMode(k),
        river: ['lena', 'yana1', 'yana2', 'yana3'].includes(k),
      },
    ]),
  ),
  bounds: BOUNDS_ALL,
  origin: 'yakutsk',
}
