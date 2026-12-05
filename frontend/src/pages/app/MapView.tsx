import { useEffect, useState } from 'react'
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
  const [leftOpen, setLeftOpen] = useState(true)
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

  const narrow = window.innerWidth < 860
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
      className={`view ${leftOpen ? '' : 'left-off'} ${dockOpen ? '' : 'dock-off'} ${sel ? 'sel-on' : ''}`}
      hidden={!shown}
    >
      <div className="map-full">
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
      >
        {shipment && <ShipmentCard s={shipment} />}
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
