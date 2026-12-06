/** Типы ответов Northway API (/api/v1). Единицы — в именах полей, даты — ISO. */

export type ApiStatus =
  'delayed' | 'risk' | 'no_data' | 'on_track' | 'delivered'
export type ResultStatus =
  | 'alternatives'
  | 'no_feasible_alternative'
  | 'insufficient_data'
  | 'not_needed'

export interface ApiNode {
  id: string
  name: string
  kind: 'org' | 'port' | 'tr' | 'dest'
  lat: number
  lng: number
  catalog_node_id: string | null
  show: boolean
  label_left: boolean
  assumption: boolean
}

export interface ApiLeg {
  id: string
  name: string
  mode: 'river' | 'sea' | 'winter_road' | 'air'
  from_node_id: string
  to_node_id: string
  catalog_segment_ids: string[]
  length_km: number | null
  depth_checked: boolean
  open_from: string | null
  open_to: string | null
  geometry: [number, number][]
  assumption: boolean
  note: string
}

export interface ApiNetwork {
  corridor_id: string
  nodes: ApiNode[]
  legs: ApiLeg[]
  bounds: [[number, number], [number, number]]
}

export interface ApiStage {
  leg_id: string | null
  label: string
  meta: string
  state: '' | 'done' | 'now' | 'risk'
}

export interface ApiShipment {
  id: string
  corridor_id: string
  as_of: string
  cargo: string
  cargo_group: string
  category: number
  consignee: string
  volume_t: number
  origin_id: string
  destination_id: string
  destination_name: string
  due_on: string
  status: ApiStatus
  status_reason: string
  status_cause?: 'finance' | null
  completion_on: string | null
  problem_leg_id: string | null
  window_closes_on: string | null
  planned_passage_on: string | null
  plan_legs: string[]
  transport: string
  mode: string
  position: { lat: number; lng: number } | null
  last_known_on: string | null
  delivered_t: number
}

export interface ApiStep {
  leg_id: string
  leg_name: string
  vessel_id: string | null
  vessel_name: string | null
  tonnes: number
  depart_on: string | null
  arrive_on: string | null
  transship_days: number
  wait_days: number
  draft_cm: number | null
  depth_margin_cm: number | null
  depth_margin_lower_cm: number | null
  limiting_segment_id: string | null
  status: 'ok' | 'blocked' | 'unknown'
  reason: string
  cost_rub: number | null
  note: string
}

export interface ApiVariant {
  id: string
  template: 'base' | 'shift' | 'split' | 'vessel'
  is_base: boolean
  title: string
  summary: string
  status: 'ok' | 'blocked' | 'unknown'
  actions: string[]
  resources: string[]
  why: string
  limits: string[]
  legs: string[]
  lots: {
    tonnes: number
    status: string
    arrive_on: string | null
    steps: ApiStep[]
  }[]
  delivered_by_due_t: number
  delivered_total_t: number
  delivered_in_navigation_t: number
  undelivered_t: number
  completion_on: string | null
  delay_days: number | null
  cost_rub: number | null
  cost_known: boolean
  min_depth_margin_cm: number | null
  min_depth_margin_lower_cm: number | null
  affected: {
    shipment_id: string
    cargo: string | null
    category: number | null
    vessel_id: string
    shift_days: number
  }[]
  tags: string[]
}

export interface ApiShipmentDetail extends ApiShipment {
  stages: ApiStage[]
  base_plan: ApiVariant
  note: string
}

export interface ApiForecastPoint {
  date: string
  value: number | null
  lower: number | null
  upper: number | null
  observed: boolean
}

export interface ApiForecast {
  corridor_id: string
  segment_id: string
  metric: string
  unit: string
  issued_at: string | null
  source: string
  version: string
  availability: 'ok' | 'no_data' | 'needs_mapping'
  reason: string
  points: ApiForecastPoint[]
}

export interface ApiShipmentForecast {
  low_water_signals?: {
    point_id: string
    name: string
    as_of: string
    level: string
    model_version: string
    horizons: { horizon_days: number; probability: number }[]
    /** water_only — только модель воды; water_and_ice — агрегатор воды и льда */
    mode?: 'water_only' | 'water_and_ice'
    cause?: 'water' | 'ice' | 'water_and_ice' | null
  }[]
  shipment_id: string
  as_of: string
  leg_id: string | null
  leg_name: string | null
  draft_cm: number | null
  threshold_cm: number | null
  planned_passage_on: string | null
  window_closes_on: string | null
  segments: ApiForecast[]
}

export interface ApiCalculation {
  id: string
  corridor_id: string
  shipment_id: string
  as_of: string
  decision_at: string
  algorithm_version: string
  input_hash: string
  created_at: string
  result_status: ResultStatus
  reason: string
  ranking_rule: string
  tradeoff: string | null
  shipment_status: { status: ApiStatus; reason: string }
  variants: ApiVariant[]
  rejected: { template: string; title: string; reason: string }[]
}

export interface ApiScenario {
  can_delete: boolean
  id: string
  calculation_id: string
  variant_id: string
  shipment_id: string
  as_of: string
  name: string
  created_at: string
}
export interface ApiAssistantMessage {
  role: 'user' | 'assistant'
  content: string
}

export interface ApiAssistantAnswer {
  answer: string
  facts: { label: string; value: string; source: string }[]
  tools_used: string[]
  mode: 'llm' | 'fallback'
}
