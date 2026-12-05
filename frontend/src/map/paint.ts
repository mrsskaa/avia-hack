import L from 'leaflet'
import { DEMO_GEO, SH, ST } from '@/data/northway'
import type { LatLng, MapGeo, SegKey, Shipment, Tone } from '@/data/northway'
import land from './land.json'

export interface PaintOptions {
  /** Геометрия сети; по умолчанию — демо-схема лендинга */
  geo?: MapGeo
  /** Все поставки среза, среди которых ищется выбранная */
  all?: Shipment[]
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
/** Тёмные подложки для тёмной темы рабочего места. */
const DARK_TILE_SOURCES: { url: string; options: L.TileLayerOptions }[] = [
  {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    options: { attribution: 'Карта © Esri, HERE, Garmin, OpenStreetMap' },
  },
  {
    url: 'https://{s}.basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png',
    options: { attribution: `${OSM} © CARTO`, subdomains: 'abcd' },
  },
]
const SWITCH_AFTER_ERRORS = 4

const isDark = () =>
  document.documentElement.dataset.theme === 'dark' &&
  window.location.pathname.startsWith('/app')

const tileLayers = new WeakMap<L.Map, L.TileLayer>()

/** Контуры суши (Natural Earth 1:50m), встроены в бандл: видны, даже если ни один тайл-сервер не ответил. */
const LAND = land as [number, number][][][]

function addTiles(map: L.Map, index = 0, dark = isDark()): void {
  const source = (dark ? DARK_TILE_SOURCES : TILE_SOURCES)[index]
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
        addTiles(map, index + 1, dark)
      }
    })
    .addTo(map)
  tileLayers.set(map, layer)
}

/** Меняет подложку при переключении темы. */
function watchTheme(map: L.Map): void {
  let dark = isDark()
  const obs = new MutationObserver(() => {
    const next = isDark()
    if (next === dark) return
    dark = next
    const old = tileLayers.get(map)
    if (old) map.removeLayer(old)
    addTiles(map, 0, dark)
  })
  obs.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['data-theme'],
  })
  map.on('unload', () => obs.disconnect())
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
  watchTheme(map)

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

function midpoint(pts: LatLng[]): LatLng {
  if (pts.length < 2) return pts[0]
  const seg = pts
    .slice(1)
    .map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]))
  let target = seg.reduce((a, b) => a + b, 0) / 2
  for (let i = 0; i < seg.length; i++) {
    if (target <= seg[i] && seg[i] > 0) {
      const t = target / seg[i]
      return [
        pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
        pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t,
      ]
    }
    target -= seg[i]
  }
  return pts[pts.length - 1]
}

export function paint(handle: MapHandle, o: PaintOptions = {}): void {
  const { map, group } = handle
  group.clearLayers()
  const geo = o.geo ?? DEMO_GEO
  const all = o.all ?? SH
  const sel = o.sel ? all.find((s) => s.id === o.sel) : undefined
  const list = o.list ?? all
  const legLine = (k: SegKey): LatLng[] => geo.legs[k]?.ll ?? []
  const isAir = (k: SegKey) => geo.legs[k]?.mode === 'air'

  Object.entries(geo.legs)
    .filter(([, leg]) => leg.river)
    .forEach(([k, leg]) =>
      line(group, leg.ll, 'lf-river', k === 'lena' ? 5 : 4),
    )
  if (o.winter !== false) {
    Object.values(geo.legs)
      .filter((leg) => leg.mode === 'winter_road')
      .forEach((leg) => line(group, leg.ll, 'lf-win', 2, '2 7'))
  }

  const background = new Set<SegKey>()
  list
    .filter((s) => !sel || s.id !== sel.id)
    .forEach((s) => s.seg.forEach((k) => background.add(k)))
  if (o.routes !== false) {
    background.forEach((k) =>
      line(group, legLine(k), 'lf-route', 3, isAir(k) ? '7 8' : undefined),
    )
  }
  if (sel) {
    sel.seg.forEach((k) =>
      line(
        group,
        legLine(k),
        'lf-sel' + (o.alt ? ' mute' : ''),
        6,
        isAir(k) ? '8 8' : undefined,
      ),
    )
  }
  if (o.alt) o.alt.forEach((k) => line(group, legLine(k), 'lf-alt', 5, '10 8'))

  if (sel?.prob && o.prob !== false && legLine(sel.prob).length) {
    line(group, legLine(sel.prob), 'lf-bad', 7, '10 8')
    L.marker(midpoint(legLine(sel.prob)), {
      interactive: false,
      keyboard: false,
      icon: L.divIcon({
        className: '',
        iconSize: [0, 0],
        html: `<div class="shoal-ic"><i></i>${o.compact ? '' : '<span>Глубина &lt; осадки</span>'}</div>`,
      }),
    }).addTo(group)
  }

  Object.entries(geo.nodes)
    .filter(([, n]) => n.show)
    .forEach(([id, n]) => {
      const active = Boolean(sel && (sel.to === id || id === geo.origin))
      const risky =
        o.badges === false
          ? 0
          : list.filter(
              (s) => s.to === id && (s.st === 'risk' || s.st === 'delayed'),
            ).length
      const label = o.compact && !active ? '' : `<b>${n.n}</b>`
      L.marker(n.ll, {
        interactive: false,
        keyboard: false,
        icon: L.divIcon({
          className: '',
          iconSize: [0, 0],
          html: `<div class="node-ic ${n.k} ${active ? 'act' : ''} ${n.left ? 'left' : ''}"><i></i>${label}${risky ? `<span class="bd">${risky}</span>` : ''}</div>`,
        }),
      }).addTo(group)
    })

  list
    .filter((s) => s.gpos)
    .forEach((s) => {
      const isSel = sel?.id === s.id
      const tone = ST[s.st][1]
      const marker = L.marker(s.gpos as LatLng, {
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
    const selPts = sel ? sel.seg.concat(o.alt ?? []).flatMap(legLine) : []
    const bounds =
      o.fit === 'sel' && selPts.length
        ? L.latLngBounds(selPts)
        : L.latLngBounds(geo.bounds)
    const pad = o.pad ?? { tl: [24, 24], br: [24, 24] }
    map.invalidateSize({ pan: false })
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
