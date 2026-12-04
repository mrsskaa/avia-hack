import { NODES, SEGMENTS, SHIPMENTS, VARIANTS } from '@/data/demo'
import type {
  CargoCategory,
  ShipmentStatus,
  TransportMode,
} from '@/types/northay'

export const STATUS_META: Record<
  ShipmentStatus,
  { label: string; tone: 'ok' | 'warn' | 'bad' | 'done' | 'none' }
> = {
  on_track: { label: 'По плану', tone: 'ok' },
  risk: { label: 'Риск задержки', tone: 'warn' },
  delayed: { label: 'Задерживается', tone: 'bad' },
  delivered: { label: 'Доставлено', tone: 'done' },
  no_data: { label: 'Недостаточно данных', tone: 'none' },
}

export const MODE_LABEL: Record<TransportMode, string> = {
  river: 'Речной',
  sea: 'Морской',
  winter_road: 'Зимник',
  air: 'Авиа',
  lighter: 'Лихтеровка',
}

export const CATEGORY_LABEL: Record<CargoCategory, string> = {
  1: '1-я категория',
  2: '2-я категория',
  3: '3-я категория',
}

export const nodeById = (id: string) => NODES.find((n) => n.id === id)
export const segmentById = (id: string) => SEGMENTS.find((s) => s.id === id)
export const shipmentById = (id: string | null | undefined) =>
  SHIPMENTS.find((s) => s.id === id)
export const variantsFor = (shipmentId: string) =>
  VARIANTS.filter((v) => v.shipmentId === shipmentId)
export const variantById = (id: string | null | undefined) =>
  VARIANTS.find((v) => v.id === id)

const nf = new Intl.NumberFormat('ru-RU')
export const formatTons = (n: number) => `${nf.format(n)} т`

export const formatMln = (n: number) =>
  `${n.toLocaleString('ru-RU', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} млн ₽`

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const [y, m, d] = iso.split('-')
  return y === '2026' ? `${d}.${m}` : `${d}.${m}.${y}`
}

export function formatDateFull(iso: string): string {
  const [y, m, d] = iso.split('-')
  return `${d}.${m}.${y}`
}

export const isAtRisk = (s: ShipmentStatus) => s === 'risk' || s === 'delayed'
