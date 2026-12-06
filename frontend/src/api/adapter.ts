/** Перевод ответов API в модель представления, которую рисуют карта, таблица и карточки. */
import type {
  LatLng,
  MapGeo,
  Shipment,
  StageKind,
  Variant,
} from '@/data/northway'
import { daysBetween, dm, fmt } from '@/lib/format'
import type {
  ApiNetwork,
  ApiShipment,
  ApiShipmentDetail,
  ApiVariant,
} from './types'

export function toGeo(net: ApiNetwork, origin = 'yakutsk'): MapGeo {
  return {
    nodes: Object.fromEntries(
      net.nodes.map((n) => [
        n.id,
        {
          n: n.name,
          k: n.kind,
          ll: [n.lat, n.lng] as LatLng,
          left: n.label_left,
          show: n.show,
        },
      ]),
    ),
    legs: Object.fromEntries(
      net.legs.map((l) => [
        l.id,
        {
          ll: l.geometry.map(([a, b]) => [a, b] as LatLng),
          mode: l.mode,
          river: l.mode === 'river',
        },
      ]),
    ),
    bounds: net.bounds,
    origin,
  }
}

function forecastText(s: ApiShipment): string {
  if (s.status === 'delivered') return dm(s.last_known_on)
  if (s.status === 'no_data') return 'нельзя оценить'
  if (s.completion_on) return dm(s.completion_on)
  return s.status === 'risk' ? 'под угрозой' : 'не в эту навигацию'
}

export function toShipment(
  s: ApiShipment | ApiShipmentDetail,
  prev?: Shipment,
): Shipment {
  const detail = 'stages' in s ? s : undefined
  const win =
    s.status === 'risk' && s.window_closes_on
      ? (() => {
          const n = daysBetween(s.as_of, s.window_closes_on)
          return n >= 0
            ? `окно закроется через ${n} дн.`
            : 'окно прохода уже закрыто'
        })()
      : undefined
  return {
    id: s.id,
    cargo: s.cargo,
    g: s.cargo_group,
    cat: s.category,
    v: s.volume_t,
    to: s.destination_id,
    toName: s.destination_name,
    seg: s.plan_legs,
    tr: s.transport,
    mode: s.mode,
    plan: dm(s.due_on),
    due: s.due_on,
    fc: forecastText(s),
    st: s.status,
    statusCause: s.status_cause ?? undefined,
    prob: s.problem_leg_id ?? undefined,
    win,
    windowCloses: s.window_closes_on,
    completion: s.completion_on,
    reason: s.status_reason,
    gpos: s.position ? [s.position.lat, s.position.lng] : undefined,
    stages: detail
      ? detail.stages.map((st) => [st.label, st.meta, st.state as StageKind])
      : (prev?.stages ?? []),
    upd: s.last_known_on ? dm(s.last_known_on) : 'нет отметок',
    note: detail?.note ?? prev?.note,
  }
}

export function toVariant(v: ApiVariant): Variant {
  const res = v.resources.length
    ? v.resources.join(', ')
    : v.actions.join('; ') || 'Без изменений'
  const d = v.completion_on
    ? dm(v.completion_on)
    : v.status === 'unknown'
      ? 'нет данных'
      : 'не пройдёт'
  return {
    id: v.id,
    t: v.title,
    s: v.summary,
    d,
    c: v.cost_rub === null ? null : v.cost_rub / 1e6,
    vol:
      `${fmt(Math.round(v.delivered_by_due_t))} т к сроку` +
      (v.undelivered_t > 0.5
        ? ` · недовоз ${fmt(Math.round(v.undelivered_t))} т`
        : ''),
    seg: v.legs,
    base: v.is_base || undefined,
    tags: v.tags,
    why: v.why,
    res,
    lim: v.limits,
    aff: v.affected.length
      ? v.affected
          .map(
            (a) =>
              `${a.shipment_id}${a.cargo ? ` (${a.cargo.toLowerCase()}, ${a.category}-я категория)` : ''} сдвигается на ${a.shift_days} дн.`,
          )
          .join('; ')
      : undefined,
    water: v.delivered_in_navigation_t,
    byDue: v.delivered_by_due_t,
    completion: v.completion_on,
    delay: v.delay_days,
  }
}
