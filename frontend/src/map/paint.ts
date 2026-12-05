import L from 'leaflet'
import {
  BOUNDS_ALL,
  G,
  GPOS,
  GS,
  GSHOAL,
  LBL_LEFT,
  N,
  SH,
  ST,
} from '@/data/northway'
import type { NodeId, SegKey, Shipment, Tone } from '@/data/northway'
import land from './land.json'

export interface PaintOptions {
  sel?: string | null
  list?: Shipment[]
  alt?: SegKey[] | null
  interactive?: boolean
  onSelect?: (id: string) => void
  fit?: 'sel' | 'all' | null
  fly?: boolean
  pad?: { tl: [number, number]; br: [number, number] }
  compact?: boolean
  badges?: boolean
  winter?: boolean
  routes?: boolean
  prob?: boolean
}

export interface MapHandle {
  map: L.Map
  group: L.LayerGroup
}

const SHIP_ICON =
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 15l2 4h14l2-4M6 15V10l6-3 6 3v5M12 4v3"/></svg>'
const TONE_COLOR: Record<Tone, string> = {
  bad: '#E0393F',
  warn: '#F5A524',
  ok: '#14A05C',
  done: '#97A1B0',
  none: '#97A1B0',
}
const NE =
  '<a href="https://www.naturalearthdata.com" target="_blank" rel="noopener">Natural Earth</a>'
const OSM =
  '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>'

/**
 * Готовые карты без API-ключей, по порядку. Если источник не отдал ни одного тайла,
 * а ошибок набралось несколько, переключаемся на следующий.
 */
const TILE_SOURCES: { url: string; options: L.TileLayerOptions }[] = [
  {
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    options: { attribution: OSM },
  },
  {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    options: { attribution: 'Карта © Esri, HERE, Garmin, OpenStreetMap' },
  },
]
const SWITCH_AFTER_ERRORS = 4

/** Контуры суши (Natural Earth 1:50m), встроены в бандл: видны, даже если ни один тайл-сервер не ответил. */
const LAND = land as [number, number][][][]

function addTiles(map: L.Map, index = 0): void {
  const source = TILE_SOURCES[index]
  if (!source) return
  let loaded = 0
  let errors = 0
  const layer = L.tileLayer(source.url, {
    ...source.options,
    maxZoom: 18,
    className: 'nw-tiles',
  })
    .on('tileload', () => {
      loaded += 1
    })
    .on('tileerror', () => {
      errors += 1
      if (loaded === 0 && errors === SWITCH_AFTER_ERRORS) {
        map.removeLayer(layer)
        addTiles(map, index + 1)
      }
    })
    .addTo(map)
}

const reducedMotion = () =>
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

/** Создаёт карту: светлая карта без ключей, под ней — встроенный контур суши. */
export function createMap(el: HTMLElement, interactive: boolean): MapHandle {
  const map = L.map(el, {
    zoomControl: false,
    attributionControl: true,
    dragging: interactive,
    scrollWheelZoom: interactive,
    doubleClickZoom: interactive,
    touchZoom: interactive,
    boxZoom: false,
    keyboard: interactive,
    zoomSnap: 0.25,
    minZoom: 3,
    // вся Россия; встроенная подложка обрезана по этой рамке
    maxBounds: [
      [35, 15],
      [84, 200],
    ],
    maxBoundsViscosity: 1,
    maxZoom: 13,
  })
  map.attributionControl.setPrefix(false)
  if (!interactive) el.classList.add('nolink')

  map.createPane('basemap').style.zIndex = '150'
  L.polygon(LAND, {
    pane: 'basemap',
    className: 'nw-land',
    interactive: false,
    smoothFactor: 0.6,
    attribution: NE,
  }).addTo(map)
  addTiles(map)

  return { map, group: L.layerGroup().addTo(map) }
}

function line(
  group: L.LayerGroup,
  pts: L.LatLngExpression[],
  className: string,
  weight: number,
  dash?: string,
) {
  return L.polyline(pts, {
    className,
    weight,
    dashArray: dash ?? undefined,
    lineCap: 'round',
    lineJoin: 'round',
    interactive: false,
  }).addTo(group)
}

export function paint(handle: MapHandle, o: PaintOptions = {}): void {
  const { map, group } = handle
  group.clearLayers()
  const sel = o.sel ? SH.find((s) => s.id === o.sel) : undefined
  const list = o.list ?? SH

  const rivers: SegKey[] = ['lena', 'yana1', 'yana2', 'yana3']
  rivers.forEach((k) => line(group, GS[k], 'lf-river', k === 'lena' ? 5 : 4))
  if (o.winter !== false) {
    const winter: SegKey[] = ['wrDep', 'wrBat']
    winter.forEach((k) => line(group, GS[k], 'lf-win', 2, '2 7'))
  }

  const background = new Set<SegKey>()
  list
    .filter((s) => !sel || s.id !== sel.id)
    .forEach((s) => s.seg.forEach((k) => background.add(k)))
  if (o.routes !== false) {
    background.forEach((k) =>
      line(group, GS[k], 'lf-route', 3, k === 'air' ? '7 8' : undefined),
    )
  }
  if (sel) {
    sel.seg.forEach((k) =>
      line(
        group,
        GS[k],
        'lf-sel' + (o.alt ? ' mute' : ''),
        6,
        k === 'air' ? '8 8' : undefined,
      ),
    )
  }
  if (o.alt) o.alt.forEach((k) => line(group, GS[k], 'lf-alt', 5, '10 8'))

  if (sel?.prob && o.prob !== false) {
    line(group, GS[sel.prob], 'lf-bad', 7, '10 8')
    L.marker(GSHOAL, {
      interactive: false,
      keyboard: false,
      icon: L.divIcon({
        className: '',
        iconSize: [0, 0],
        html: `<div class="shoal-ic"><i></i>${o.compact ? '' : '<span>Перекат: глубина &lt; осадки</span>'}</div>`,
      }),
    }).addTo(group)
  }

  ;(Object.entries(G) as [NodeId, L.LatLngTuple][]).forEach(([id, ll]) => {
    const n = N[id]
    const active = Boolean(sel && (sel.to === id || id === 'yakutsk'))
    const risky =
      o.badges === false
        ? 0
        : list.filter(
            (s) => s.to === id && (s.st === 'risk' || s.st === 'delayed'),
          ).length
    const label = o.compact && !active ? '' : `<b>${n.n}</b>`
    L.marker(ll, {
      interactive: false,
      keyboard: false,
      icon: L.divIcon({
        className: '',
        iconSize: [0, 0],
        html: `<div class="node-ic ${n.k} ${active ? 'act' : ''} ${LBL_LEFT[id] ? 'left' : ''}"><i></i>${label}${risky ? `<span class="bd">${risky}</span>` : ''}</div>`,
      }),
    }).addTo(group)
  })

  list
    .filter((s) => GPOS[s.id])
    .forEach((s) => {
      const isSel = sel?.id === s.id
      const tone = ST[s.st][1]
      const marker = L.marker(GPOS[s.id], {
        interactive: Boolean(o.interactive),
        keyboard: Boolean(o.interactive),
        title: `${s.id}, ${s.cargo}, ${ST[s.st][0]}`,
        zIndexOffset: isSel ? 1000 : 500,
        icon: L.divIcon({
          className: '',
          iconSize: [0, 0],
          html: `<div class="cargo-ic ${isSel ? 'sel' : ''}" style="color:${TONE_COLOR[tone]}">${s.st === 'risk' || s.st === 'delayed' ? '<span class="h"></span>' : ''}<span class="b">${SHIP_ICON}</span>${isSel ? `<span class="lb">${s.id}</span>` : ''}</div>`,
        }),
      }).addTo(group)
      if (o.onSelect) {
        const onSelect = o.onSelect
        marker.on('click', () => onSelect(s.id))
        marker.on('keypress', (e) => {
          if ((e as L.LeafletKeyboardEvent).originalEvent.key === 'Enter')
            onSelect(s.id)
        })
      }
    })

  if (o.fit) {
    const bounds =
      o.fit === 'sel' && sel
        ? L.latLngBounds(sel.seg.concat(o.alt ?? []).flatMap((k) => GS[k]))
        : L.latLngBounds(BOUNDS_ALL)
    const pad = o.pad ?? { tl: [24, 24], br: [24, 24] }
    const size = map.getSize()
    if (!size.x || !size.y) return
    // Панели превью сжимаются на мобильных устройствах вместе с картой.
    const sx = Math.min(1, (size.x * 0.75) / (pad.tl[0] + pad.br[0] || 1))
    const sy = Math.min(1, (size.y * 0.75) / (pad.tl[1] + pad.br[1] || 1))
    const fitOptions = {
      paddingTopLeft: L.point(pad.tl[0] * sx, pad.tl[1] * sy),
      paddingBottomRight: L.point(pad.br[0] * sx, pad.br[1] * sy),
    }
    if (o.fly && !reducedMotion())
      map.flyToBounds(bounds, { ...fitOptions, duration: 0.7 })
    else map.fitBounds(bounds, { ...fitOptions, animate: false })
  }
}
