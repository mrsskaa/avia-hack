import { createContext, useContext } from 'react'
import type { ReactNode } from 'react'
import type { MapGeo, Shipment, Variant } from '@/data/northway'
import type {
  ApiCalculation,
  ApiForecast,
  ApiShipmentForecast,
} from '@/api/types'

export type View = 'map' | 'table' | 'scn'
export type PanelTab = 'card' | 'fc' | 'vars'
export type StatusFilter = 'all' | 'att' | 'nd'
export type ExtraFilter = 'fuel' | 'cat1' | null
/** ok — срез загружен; stale — дату сдвинули, нужен пересчёт; calc — идёт запрос; loading — первая загрузка; srcerr — API недоступен */
export type LoadState = 'ok' | 'stale' | 'calc' | 'loading' | 'srcerr'
export type DemoState = 'nodata' | 'noalt'
export type SortKey =
  'id' | 'cargo' | 'v' | 'to' | 'mode' | 'plan' | 'fc' | 'st'
export type Async = 'idle' | 'loading' | 'ok' | 'error'

export interface SavedScenario {
  canDelete?: boolean
  id: string
  s: string
  v: string
  name: string
  at: string
  calculationId?: string
  asOf?: string
  /** Старое сохранение из браузера, которое нельзя сопоставить с расчётом на сервере */
  local?: boolean
}

/** День навигации 0 = 15.07.2026; 21 = 05.08 — срез демо по умолчанию */
export const DEFAULT_DAY = 21
export const MAX_DAY = 77
export const dayOf = (iso: string) =>
  (Date.parse(iso) - Date.parse(dayToIso(0))) / 86_400_000
export const dayToIso = (d: number): string =>
  new Date(Date.UTC(2026, 6, 15 + d)).toISOString().slice(0, 10)

export const isAttention = (s: Shipment) =>
  s.st === 'risk' || s.st === 'delayed'

export interface AppController {
  view: View
  setView: (v: View) => void
  sel: string | null
  ptab: PanelTab
  setPtab: (t: PanelTab) => void
  vsel: Record<string, string>
  chooseVariant: (shipmentId: string, variantId: string) => void
  filter: StatusFilter
  setFilter: (f: StatusFilter) => void
  extra: ExtraFilter
  toggleExtra: (x: Exclude<ExtraFilter, null>) => void
  q: string
  setQ: (q: string) => void
  resetFilters: () => void
  saved: SavedScenario[]
  scenarioState: Async
  retryScenarios: () => void
  openScenario: (calculation: ApiCalculation, variantId: string) => void
  scnActive: string | null
  setScnActive: (id: string | null) => void
  day: number
  setDay: (d: number) => void
  asOf: string
  st: LoadState
  error: string | null
  retry: () => void
  sort: [SortKey, 1 | -1]
  setSort: (k: SortKey) => void
  all: Shipment[]
  geo: MapGeo | null
  visible: Shipment[]
  select: (id: string | null, tab?: PanelTab) => void
  shipment: Shipment | undefined
  detailState: Async
  calc: ApiCalculation | null
  calcState: Async
  variants: Variant[] | undefined
  forecast: ApiShipmentForecast | null
  forecastState: Async
  corridorForecast: ApiForecast | null
  currentVariant: (s: Shipment) => Variant | undefined
  saveScenario: (s: Shipment) => void
  removeScenario: (id: string) => void
  demoState: (s: DemoState) => void
  recalc: () => void
  toast: ReactNode
  toastOn: boolean
  showToast: (node: ReactNode) => void
}

export const Ctx = createContext<AppController | null>(null)

export function useApp(): AppController {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useApp: нет AppProvider')
  return ctx
}
