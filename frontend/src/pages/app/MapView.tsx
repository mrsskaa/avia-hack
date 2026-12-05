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
  const [legendMini, setLegendMini] = useState(true)
  const [refit, setRefit] = useState(0)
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
      ? { tl: [20, 80], br: [20, window.innerHeight * 0.46] }
      : { tl: [390, 100], br: [sel ? 470 : 40, 160] },
  }

  return (
    <div className="view" hidden={!shown}>
      <div className="map-full">
        <RouteMap
          options={options}
          fitKey={`${sel ?? 'all'}:${refit}:${geo ? 1 : 0}`}
          role="application"
          label="Карта бассейна Яны с поставками"
          onMap={setMap}
        />
      </div>
      <KpiBar />
      <ShipmentList chipsOpen={chipsOpen} onChips={setChipsOpen} />
      <aside
        className={`fp p-right ${shipment ? '' : 'off'}`}
        aria-label="Карточка поставки"
      >
        {shipment && <ShipmentCard s={shipment} />}
      </aside>
      <div className={`fp legend-fp ${legendMini ? 'mini' : ''}`}>
        <h4>
          Обозначения{' '}
          <button
            className="ibtn"
            style={{ width: 28, height: 28, border: 0 }}
            aria-label="Показать легенду"
            onClick={() => setLegendMini((v) => !v)}
          >
            <Icon name="info" />
          </button>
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
          <li>
            <span className="note">Схема условная, масштаб не соблюдён</span>
          </li>
        </ul>
      </div>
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
      <Dock />
      <Overlay />
    </div>
  )
}
