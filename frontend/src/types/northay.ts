export type ShipmentStatus =
  'on_track' | 'risk' | 'delayed' | 'delivered' | 'no_data'

export type TransportMode = 'river' | 'sea' | 'winter_road' | 'air' | 'lighter'

export type CargoCategory = 1 | 2 | 3

export type CargoGroup =
  'Топливо' | 'Продукты' | 'Медикаменты' | 'Уголь' | 'Стройматериалы'

export type NodeKind = 'origin' | 'port' | 'transfer' | 'destination'

export interface MapNode {
  id: string
  name: string
  kind: NodeKind
  x: number
  y: number
  label?: 'left' | 'right' | 'top' | 'bottom'
}

export interface Segment {
  id: string
  from: string
  to: string
  mode: TransportMode
  name: string
  path: string
}

export type StageState = 'done' | 'current' | 'planned' | 'risk'

export interface Stage {
  label: string
  place: string
  date: string
  state: StageState
}

export interface Shipment {
  id: string
  cargo: string
  group: CargoGroup
  category: CargoCategory
  volume: number
  originId: string
  destinationId: string
  segments: string[]
  transport: TransportMode
  vessel: string
  plannedDate: string
  forecast: { date: string | null; note: string }
  status: ShipmentStatus
  riskReason?: string
  problemSegmentId?: string
  position?: { x: number; y: number }
  dataUpdated: string
  stages: Stage[]
  stockNote?: string
}

export interface Variant {
  id: string
  shipmentId: string
  kind: 'base' | 'alt'
  title: string
  summary: string
  transport: string
  modes: TransportMode[]
  volume: string
  departure: string
  delivery: string
  deliverySortKey: string
  costMln: number
  segments: string[]
  why: string
  resources: string
  constraints: string[]
  affects: { shipmentId: string; change: string }[]
  tags: string[]
  waterDelivered: number
}

export interface ForecastPoint {
  date: string
  observed: number | null
  forecast: number | null
  low: number | null
  high: number | null
}

export interface SavedScenario {
  id: string
  name: string
  shipmentId: string
  variantId: string
  savedAt: string
}
