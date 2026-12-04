import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { DEFAULT_LAYERS, type MapLayers } from '@/components/RouteMap/layers'
import { SHIPMENTS } from '@/data/demo'
import type { SavedScenario } from '@/types/northay'
import { shipmentById, variantById, variantsFor } from '@/utils/northay'
import { AppTopBar } from './app/AppTopBar'
import { KpiStrip } from './app/KpiStrip'
import { MapWorkspace } from './app/MapWorkspace'
import { ScenariosView } from './app/ScenariosView'
import { ShipmentsTable } from './app/ShipmentsTable'
import {
  EMPTY_FILTERS,
  applyFilters,
  loadScenarios,
  storeScenarios,
  type AppView,
  type CalcState,
  type Filters,
  type PanelTab,
} from './app/filters'
import styles from './app/App.module.css'

/** Основная рабочая страница Northay: карта, поставки, сценарии. */
export function AppPage() {
  const [params, setParams] = useSearchParams()
  const view = (params.get('view') as AppView | null) ?? 'map'
  const selectedId =
    params.get('shipment') ?? (params.has('view') ? null : 'NH-014')
  const selected = shipmentById(selectedId) ?? null

  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS)
  const [layers, setLayers] = useState<MapLayers>(DEFAULT_LAYERS)
  const [panelTab, setPanelTab] = useState<PanelTab>('details')
  const [variantChoice, setVariantChoice] = useState<Record<string, string>>({})
  const [scenarios, setScenarios] = useState<SavedScenario[]>(loadScenarios)
  const [analysisDate, setAnalysisDate] = useState('2026-08-05')
  const [calc, setCalc] = useState<CalcState>('loading')
  const [toast, setToast] = useState<string | null>(null)

  // Короткая загрузка демо-набора при входе
  useEffect(() => {
    const t = window.setTimeout(() => setCalc('ready'), 450)
    return () => window.clearTimeout(t)
  }, [])

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 3200)
    return () => window.clearTimeout(t)
  }, [toast])

  useEffect(() => {
    document.title = 'Northay — оперативная карта'
    return () => {
      document.title = 'Northay — корректировка логистики северного завоза'
    }
  }, [])

  const visible = useMemo(() => applyFilters(SHIPMENTS, filters), [filters])

  const update = (next: Record<string, string | null>, replace = false) => {
    const p = new URLSearchParams(params)
    Object.entries(next).forEach(([k, v]) => {
      if (v === null) p.delete(k)
      else p.set(k, v)
    })
    setParams(p, { replace })
  }

  const selectShipment = (id: string | null, tab: PanelTab = 'details') => {
    setPanelTab(tab)
    update({ shipment: id, view: id ? 'map' : view })
  }

  const chosenVariantId = selected
    ? (variantChoice[selected.id] ??
      variantsFor(selected.id).find((v) => v.kind === 'alt')?.id ??
      null)
    : null

  const saveScenario = () => {
    if (!selected || !chosenVariantId) return
    const v = variantById(chosenVariantId)!
    const entry: SavedScenario = {
      id: `${selected.id}-${v.id}`,
      name: `${selected.id} · ${v.title}`,
      shipmentId: selected.id,
      variantId: v.id,
      savedAt: new Date().toLocaleString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      }),
    }
    const next = [entry, ...scenarios.filter((s) => s.id !== entry.id)]
    setScenarios(next)
    storeScenarios(next)
    setToast(`Сценарий «${entry.name}» сохранён`)
  }

  const removeScenario = (id: string) => {
    const next = scenarios.filter((s) => s.id !== id)
    setScenarios(next)
    storeScenarios(next)
  }

  const changeDate = (date: string) => {
    setAnalysisDate(date)
    setCalc(date === '2026-08-05' ? 'ready' : 'stale')
  }

  const recalc = () => {
    setCalc('calculating')
    window.setTimeout(() => {
      setAnalysisDate('2026-08-05')
      setCalc('ready')
      setToast('Пересчёт выполнен. В демо доступен только срез на 05.08.2026')
    }, 1200)
  }

  return (
    <div className={styles.app}>
      <AppTopBar
        view={view}
        onView={(v) => update({ view: v })}
        analysisDate={analysisDate}
        onDate={changeDate}
        savedCount={scenarios.length}
      />

      <KpiStrip
        shipments={SHIPMENTS}
        filters={filters}
        onFilter={(status) =>
          setFilters((f) => ({
            ...f,
            status: f.status === status ? 'all' : status,
          }))
        }
        calc={calc}
        onRecalc={recalc}
      />

      <div className={styles.body}>
        {view === 'map' && (
          <MapWorkspace
            loading={calc === 'loading'}
            calculating={calc === 'calculating'}
            shipments={visible}
            filters={filters}
            onFilters={setFilters}
            layers={layers}
            onLayers={setLayers}
            selected={selected}
            onSelect={selectShipment}
            panelTab={panelTab}
            onPanelTab={setPanelTab}
            chosenVariantId={chosenVariantId}
            onChooseVariant={(id) =>
              selected && setVariantChoice((c) => ({ ...c, [selected.id]: id }))
            }
            onSave={saveScenario}
            isSaved={scenarios.some(
              (s) =>
                s.shipmentId === selected?.id &&
                s.variantId === chosenVariantId,
            )}
          />
        )}
        {view === 'table' && (
          <ShipmentsTable
            shipments={visible}
            filters={filters}
            onFilters={setFilters}
            onOpen={(id) => selectShipment(id)}
          />
        )}
        {view === 'scenarios' && (
          <ScenariosView
            scenarios={scenarios}
            onRemove={removeScenario}
            onOpen={(shipmentId, variantId) => {
              setVariantChoice((c) => ({ ...c, [shipmentId]: variantId }))
              setPanelTab('variants')
              update({ view: 'map', shipment: shipmentId })
            }}
            onGoMap={() => update({ view: 'map', shipment: 'NH-014' })}
          />
        )}
      </div>

      <div className={styles.toastRegion} role="status" aria-live="polite">
        {toast && <div className={styles.toast}>{toast}</div>}
      </div>
    </div>
  )
}
