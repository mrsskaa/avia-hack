import type {
  CargoGroup,
  SavedScenario,
  Shipment,
  ShipmentStatus,
  TransportMode,
} from '@/types/northay'

export interface Filters {
  group: CargoGroup | 'all'
  status: ShipmentStatus | 'attention' | 'all'
  transport: TransportMode | 'all'
  search: string
}

export const EMPTY_FILTERS: Filters = {
  group: 'all',
  status: 'all',
  transport: 'all',
  search: '',
}

export function applyFilters(list: Shipment[], f: Filters): Shipment[] {
  const q = f.search.trim().toLowerCase()
  return list.filter((s) => {
    if (f.group !== 'all' && s.group !== f.group) return false
    if (
      f.status === 'attention' &&
      !(s.status === 'risk' || s.status === 'delayed')
    )
      return false
    if (f.status !== 'all' && f.status !== 'attention' && s.status !== f.status)
      return false
    if (f.transport !== 'all' && s.transport !== f.transport) return false
    if (q && !`${s.id} ${s.cargo} ${s.group}`.toLowerCase().includes(q))
      return false
    return true
  })
}

export const activeFilterCount = (f: Filters) =>
  (f.group !== 'all' ? 1 : 0) +
  (f.status !== 'all' ? 1 : 0) +
  (f.transport !== 'all' ? 1 : 0)

const STORAGE_KEY = 'northay.scenarios.v1'

export function loadScenarios(): SavedScenario[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as SavedScenario[]) : []
  } catch {
    return []
  }
}

export function storeScenarios(list: SavedScenario[]) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(list))
  } catch {
    // хранилище недоступно — сценарии живут до перезагрузки страницы
  }
}

export type AppView = 'map' | 'table' | 'scenarios'
export type PanelTab = 'details' | 'forecast' | 'variants'
export type CalcState = 'loading' | 'ready' | 'stale' | 'calculating'
