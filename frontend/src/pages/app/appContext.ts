import { createContext, useContext } from 'react'
import type { ReactNode } from 'react'
import type { Shipment, Variant } from '@/data/northway'

export type View = 'map' | 'table' | 'scn'
export type PanelTab = 'card' | 'fc' | 'vars'
export type StatusFilter = 'all' | 'att' | 'nd'
export type ExtraFilter = 'fuel' | 'cat1' | null
export type LoadState = 'ok' | 'stale' | 'calc' | 'loading' | 'srcerr'
export type DemoState =
  'loading' | 'calc' | 'srcerr' | 'nodata' | 'noalt' | 'ok'
export type SortKey =
  'id' | 'cargo' | 'v' | 'to' | 'mode' | 'plan' | 'fc' | 'st'

export interface SavedScenario {
  id: string
  s: string
  v: string
  name: string
  at: string
}

export const DEFAULT_DAY = 21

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
  scnActive: string | null
  setScnActive: (id: string | null) => void
  day: number
  setDay: (d: number) => void
  st: LoadState
  sort: [SortKey, 1 | -1]
  setSort: (k: SortKey) => void
  visible: Shipment[]
  select: (id: string | null, tab?: PanelTab) => void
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
