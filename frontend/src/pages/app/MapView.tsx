import { useEffect, useRef, useState } from 'react'
import type L from 'leaflet'
import { Icon } from '@/components/Icon'
import type { MapGeo } from '@/data/northway'
import { RouteMap } from '@/map/RouteMap'
import type { PaintOptions } from '@/map/paint'
import { useApp } from './appContext'
import { Dock } from './Dock'
import { KpiBar } from './KpiBar'
import { Overlay } from './Overlay'
import { ShipmentCard } from './ShipmentCard'
import { ShipmentList } from './ShipmentList'

const EMPTY_GEO: MapGeo = {
  nodes: {},
  legs: {},
  bounds: [
    [61.6, 122.4],
    [72.5, 140.8],
  ],
  origin: '',
}

export function MapView() {
  const {
    view,
    sel,
    ptab,
    visible,
    select,
    currentVariant,
    shipment,
    all,
    geo,
  } = useApp()
  const [map, setMap] = useState<L.Map | null>(null)
  const [chipsOpen, setChipsOpen] = useState(false)
  const [refit, setRefit] = useState(0)
  const [narrow, setNarrow] = useState(
    () => window.matchMedia('(max-width: 859px)').matches,
  )
  const [leftOpen, setLeftOpen] = useState(() => window.innerWidth >= 860)
  const [detail, setDetail] = useState<{
    id: string | null
    size: 'compact' | 'collapsed' | 'expanded'
  }>({ id: null, size: 'compact' })
  if (detail.id !== sel) setDetail({ id: sel, size: 'compact' })
  const detailSize = detail.size

  const drag = useRef<{ y: number; height: number; available: number } | null>(
    null,
  )
  const [dragHeight, setDragHeight] = useState<number | null>(null)

  function moveSheet(up: boolean) {
    if (!up && detailSize === 'collapsed') {
      select(null)
      return
    }
    const size = up
      ? detailSize === 'collapsed'
        ? 'compact'
        : 'expanded'
      : detailSize === 'expanded'
        ? 'compact'
        : 'collapsed'
    setDetail({ id: sel, size })
  }

  useEffect(() => {
    const query = window.matchMedia('(max-width: 859px)')
    const update = () => setNarrow(query.matches)
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])
  const [dockOpen, setDockOpen] = useState(true)
  const shown = view === 'map'
  const variant = shipment ? currentVariant(shipment) : undefined
  const alt =
    shipment && ptab === 'vars' && variant && !variant.base ? variant.seg : null

  useEffect(() => {
    if (!map) return
    const resize = () => map.invalidateSize()
    window.addEventListener('resize', resize)
    return () => window.removeEventListener('resize', resize)
  }, [map])

  useEffect(() => {
    if (shown && map) map.invalidateSize()
  }, [shown, map])

  const options: PaintOptions = {
    geo: geo ?? EMPTY_GEO,
    all: shipment ? all.map((s) => (s.id === shipment.id ? shipment : s)) : all,
    sel,
    list: visible,
    alt,
    interactive: true,
    onSelect: (id) => select(id),
    fit: sel ? 'sel' : 'all',
    fly: true,
    pad: narrow
      ? { tl: [24, 64], br: [24, 28] }
      : {
          tl: [leftOpen ? 390 : 40, 100],
          br: [sel ? 470 : 40, dockOpen ? 160 : 40],
        },
  }

  return (
    <div
      className={`view ${leftOpen ? '' : 'left-off'} ${dockOpen ? '' : 'dock-off'} ${shipment ? 'sel-on' : ''} detail-${detailSize}`}
      hidden={!shown}
    >
      <div
        className="map-full"
        style={
          narrow && dragHeight !== null ? { bottom: dragHeight } : undefined
        }
      >
        <RouteMap
          options={options}
          fitKey={`${sel ?? 'all'}:${refit}:${geo ? 1 : 0}:${leftOpen}:${dockOpen}:${narrow}`}
          role="application"
          label="Карта бассейна Яны с поставками"
          onMap={setMap}
        />
      </div>
      <KpiBar />
      {leftOpen && (
        <ShipmentList
          chipsOpen={chipsOpen}
          onChips={setChipsOpen}
          onCollapse={() => setLeftOpen(false)}
        />
      )}
      <aside
        className={`fp p-right ${shipment ? '' : 'off'}`}
        aria-label="Карточка поставки"
        style={
          narrow && dragHeight !== null ? { height: dragHeight } : undefined
        }
      >
        {shipment && (
          <>
            <button
              className="mobile-sheet-controls sheet-handle"
              aria-label="Изменить высоту карточки поставки"
              aria-expanded={detailSize !== 'collapsed'}
              onKeyDown={(e) => {
                if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
                  e.preventDefault()
                  moveSheet(e.key === 'ArrowUp')
                }
                if (e.key === 'Escape') select(null)
              }}
              onClick={(e) => {
                if (e.detail === 0) moveSheet(detailSize !== 'expanded')
              }}
              onPointerDown={(e) => {
                if (!e.isPrimary || e.button !== 0) return
                const sheet = e.currentTarget.parentElement!
                drag.current = {
                  y: e.clientY,
                  height: sheet.getBoundingClientRect().height,
                  available:
                    sheet.parentElement!.getBoundingClientRect().height,
                }
                e.currentTarget.setPointerCapture(e.pointerId)
              }}
              onPointerMove={(e) => {
                const start = drag.current
                if (!start) return
                setDragHeight(
                  Math.max(
                    60,
                    Math.min(
                      start.available * 0.9,
                      start.height + start.y - e.clientY,
                    ),
                  ),
                )
              }}
              onPointerUp={(e) => {
                const start = drag.current
                drag.current = null
                setDragHeight(null)
                if (start && Math.abs(start.y - e.clientY) > 24) {
                  moveSheet(start.y > e.clientY)
                }
              }}
              onPointerCancel={() => {
                drag.current = null
                setDragHeight(null)
              }}
              onLostPointerCapture={() => {
                drag.current = null
                setDragHeight(null)
              }}
            >
              <span className="sheet-grip" aria-hidden="true" />
              <span>{shipment.id}</span>
            </button>
            <ShipmentCard s={shipment} />
          </>
        )}
      </aside>
      <div className="fp legend-fp" tabIndex={0} aria-label="Обозначения">
        <h4>
          Обозначения <Icon name="info" />
        </h4>
        <ul>
          <li>
            <span className="lgl"></span>Плановый маршрут
          </li>
          <li>
            <span className="lgl alt"></span>Модельный вариант
          </li>
          <li>
            <span className="lgl bad"></span>Проблемный участок
          </li>
          <li>
            <span className="lgl win"></span>Зимник
          </li>
        </ul>
      </div>
      {!leftOpen && (
        <button
          className="fp reopen reopen-left"
          onClick={() => setLeftOpen(true)}
        >
          <Icon name="table" />
          Поставки <span className="tnum">{visible.length}</span>
        </button>
      )}
      {!dockOpen && (
        <button
          className="fp reopen reopen-dock"
          onClick={() => setDockOpen(true)}
        >
          <Icon name="cal" />
          Дата анализа и глубина
        </button>
      )}
      <div className={`fp zoom ${sel ? '' : 'wide'}`}>
        <button aria-label="Приблизить" onClick={() => map?.zoomIn()}>
          <Icon name="plus" />
        </button>
        <button aria-label="Отдалить" onClick={() => map?.zoomOut()}>
          <Icon name="minus" />
        </button>
        <button
          aria-label="Весь бассейн"
          onClick={() => setRefit((n) => n + 1)}
        >
          <Icon name="target" />
        </button>
      </div>
      {dockOpen && <Dock onCollapse={() => setDockOpen(false)} />}
      <Overlay />
    </div>
  )
}
