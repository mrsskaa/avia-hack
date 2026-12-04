import { useState } from 'react'
import { Icon } from '@/components/Icon/Icon'
import { MapLegend } from '@/components/MapLegend/MapLegend'
import { RouteMap } from '@/components/RouteMap/RouteMap'
import type { MapLayers } from '@/components/RouteMap/layers'
import { StatusBadge } from '@/components/StatusBadge/StatusBadge'
import type { Shipment } from '@/types/northay'
import { formatDate, formatTons, nodeById, variantById } from '@/utils/northay'
import { FilterControls } from './FilterControls'
import { ShipmentPanel } from './ShipmentPanel'
import { activeFilterCount, type Filters, type PanelTab } from './filters'
import styles from './App.module.css'

interface MapWorkspaceProps {
  loading: boolean
  calculating: boolean
  shipments: Shipment[]
  filters: Filters
  onFilters: (f: Filters) => void
  layers: MapLayers
  onLayers: (l: MapLayers) => void
  selected: Shipment | null
  onSelect: (id: string | null, tab?: PanelTab) => void
  panelTab: PanelTab
  onPanelTab: (t: PanelTab) => void
  chosenVariantId: string | null
  onChooseVariant: (id: string) => void
  onSave: () => void
  isSaved: boolean
}

const LAYER_LABELS: { key: keyof MapLayers; label: string }[] = [
  { key: 'routes', label: 'Маршруты поставок' },
  { key: 'problems', label: 'Проблемные участки' },
  { key: 'winter', label: 'Зимники' },
  { key: 'labels', label: 'Подписи' },
]

export function MapWorkspace({
  loading,
  calculating,
  shipments,
  filters,
  onFilters,
  layers,
  onLayers,
  selected,
  onSelect,
  panelTab,
  onPanelTab,
  chosenVariantId,
  onChooseVariant,
  onSave,
  isSaved,
}: MapWorkspaceProps) {
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [layersOpen, setLayersOpen] = useState(false)
  const count = activeFilterCount(filters)

  const showVariant =
    selected && panelTab === 'variants' && chosenVariantId
      ? (variantById(chosenVariantId)?.segments ?? null)
      : null

  const sorted = [...shipments].sort((a, b) => rank(a) - rank(b))

  return (
    <div className={`${styles.workspace} ${selected ? styles.hasPanel : ''}`}>
      {/* Список поставок */}
      <aside className={styles.listPanel} aria-label="Список поставок">
        <div className={styles.listHead}>
          <label className={styles.search}>
            <Icon name="search" size={18} />
            <span className="visually-hidden">Поиск поставки</span>
            <input
              type="search"
              placeholder="Поставка или груз"
              value={filters.search}
              onChange={(e) =>
                onFilters({ ...filters, search: e.target.value })
              }
            />
          </label>
          <button
            type="button"
            className={`${styles.iconBtn} ${count ? styles.iconBtnOn : ''}`}
            aria-expanded={filtersOpen}
            aria-controls="map-filters"
            onClick={() => setFiltersOpen((v) => !v)}
          >
            <Icon name="filter" size={18} />
            <span className="visually-hidden">Фильтры</span>
            {count > 0 && <span className={styles.dotCount}>{count}</span>}
          </button>
        </div>
        {filtersOpen && (
          <div id="map-filters" className={styles.filtersBox}>
            <FilterControls filters={filters} onChange={onFilters} />
          </div>
        )}

        <p className={styles.listMeta}>
          {loading ? 'Загрузка поставок…' : `${shipments.length} из 8 поставок`}
        </p>

        <ul className={styles.list}>
          {loading &&
            Array.from({ length: 5 }).map((_, i) => (
              <li key={i} className={styles.skeleton} aria-hidden="true" />
            ))}
          {!loading &&
            sorted.map((s) => (
              <li key={s.id}>
                <button
                  type="button"
                  className={`${styles.listItem} ${selected?.id === s.id ? styles.listItemActive : ''}`}
                  aria-current={selected?.id === s.id ? 'true' : undefined}
                  onClick={() => onSelect(s.id)}
                >
                  <span className={styles.listTop}>
                    <span className={styles.listId}>{s.id}</span>
                    <StatusBadge status={s.status} />
                  </span>
                  <span className={styles.listTitle}>{s.cargo}</span>
                  <span className={styles.listMetaRow}>
                    {formatTons(s.volume)} → {nodeById(s.destinationId)?.name} ·
                    план {formatDate(s.plannedDate)}
                  </span>
                </button>
              </li>
            ))}
          {!loading && shipments.length === 0 && (
            <li className={styles.empty}>
              <p>Нет поставок с такими условиями</p>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() =>
                  onFilters({
                    group: 'all',
                    status: 'all',
                    transport: 'all',
                    search: '',
                  })
                }
              >
                Показать все поставки
              </button>
            </li>
          )}
        </ul>
      </aside>

      {/* Карта */}
      <section className={styles.mapArea} aria-label="Оперативная карта">
        <RouteMap
          shipments={shipments}
          selectedId={selected?.id ?? null}
          variantSegments={showVariant}
          layers={layers}
          onSelect={(id) => onSelect(id)}
          ariaLabel="Схема бассейна Яны с поставками северного завоза (демо)"
          viewBox="270 25 660 600"
          transitionName="workspace-map"
        />

        <div className={styles.mapTools}>
          <button
            type="button"
            className={`${styles.toolBtn} ${layersOpen ? styles.toolBtnOn : ''}`}
            aria-expanded={layersOpen}
            aria-controls="map-layers"
            onClick={() => setLayersOpen((v) => !v)}
          >
            <Icon name="layers" size={18} /> Слои карты
          </button>
          {layersOpen && (
            <fieldset id="map-layers" className={styles.layersBox}>
              <legend className="visually-hidden">Видимые слои</legend>
              {LAYER_LABELS.map((l) => (
                <label key={l.key} className={styles.check}>
                  <input
                    type="checkbox"
                    checked={layers[l.key]}
                    onChange={(e) =>
                      onLayers({ ...layers, [l.key]: e.target.checked })
                    }
                  />
                  {l.label}
                </label>
              ))}
              <p className={styles.layersHint}>
                Слои меняют отображение, а не выборку поставок
              </p>
            </fieldset>
          )}
        </div>

        <div className={styles.mapLegend}>
          <details>
            <summary>Обозначения</summary>
            <MapLegend />
          </details>
        </div>

        <p className={styles.mapSource}>
          Схема условная · данные синтетические
        </p>

        {calculating && (
          <div className={styles.mapOverlay} role="status">
            <span className={styles.spinner} aria-hidden="true" />
            Пересчёт…
          </div>
        )}
      </section>

      {selected && (
        <ShipmentPanel
          shipment={selected}
          tab={panelTab}
          onTab={onPanelTab}
          onClose={() => onSelect(null)}
          chosenVariantId={chosenVariantId}
          onChooseVariant={onChooseVariant}
          onSave={onSave}
          isSaved={isSaved}
        />
      )}
    </div>
  )
}

function rank(s: Shipment) {
  return { delayed: 0, risk: 1, no_data: 2, on_track: 3, delivered: 4 }[
    s.status
  ]
}
