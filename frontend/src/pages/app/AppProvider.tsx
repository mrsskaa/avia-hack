import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Icon } from '@/components/Icon'
import { api, ApiError } from '@/api/client'
import { toGeo, toShipment, toVariant } from '@/api/adapter'
import type {
  ApiCalculation,
  ApiForecast,
  ApiScenario,
  ApiShipmentForecast,
} from '@/api/types'
import type { MapGeo, Shipment, Variant } from '@/data/northway'
import { dm } from '@/lib/format'
import {
  Ctx,
  DEFAULT_DAY,
  MAX_DAY,
  dayOf,
  dayToIso,
  isAttention,
} from './appContext'
import type {
  AppController,
  Async,
  DemoState,
  ExtraFilter,
  LoadState,
  PanelTab,
  SavedScenario,
  SortKey,
  StatusFilter,
  View,
} from './appContext'

const CORRIDOR = 'yana'
const LIMITING_SEGMENT = 'yana-bar'
const LEGACY_KEY = 'northway:scn'

function loadLegacy(): SavedScenario[] {
  try {
    const items = JSON.parse(
      localStorage.getItem(LEGACY_KEY) ?? '[]',
    ) as SavedScenario[]
    return items.map((x) => ({ ...x, id: `local:${x.id}`, local: true }))
  } catch {
    return []
  }
}

function dropLegacy(id: string) {
  try {
    const items = JSON.parse(
      localStorage.getItem(LEGACY_KEY) ?? '[]',
    ) as SavedScenario[]
    localStorage.setItem(
      LEGACY_KEY,
      JSON.stringify(items.filter((x) => `local:${x.id}` !== id)),
    )
  } catch {
    /* хранилище недоступно */
  }
}

const stamp = (iso: string) => {
  const d = new Date(iso)
  return (
    d.toLocaleDateString('ru-RU') +
    ', ' +
    d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
  )
}

const fromApi = (x: ApiScenario): SavedScenario => ({
  canDelete: x.can_delete,
  id: x.id,
  s: x.shipment_id,
  v: x.variant_id,
  name: x.name,
  at: stamp(x.created_at),
  calculationId: x.calculation_id,
  asOf: x.as_of,
})

const message = (e: unknown) =>
  e instanceof ApiError ? e.message : 'Не удалось получить данные'

const aborted = (e: unknown) => (e as Error)?.name === 'AbortError'

interface Loaded<T> {
  key: string
  value?: T
  error?: string
}

interface Slice {
  geo: MapGeo
  all: Shipment[]
  corridorForecast: ApiForecast
}

export function AppProvider({
  initialSel,
  children,
}: {
  initialSel: string | null
  children: ReactNode
}) {
  const [view, setView] = useState<View>('map')
  const [sel, setSel] = useState<string | null>(initialSel ?? 'NH-014')
  const [ptab, setPtab] = useState<PanelTab>(initialSel ? 'vars' : 'card')
  const [vsel, setVsel] = useState<Record<string, string>>({})
  const [filter, setFilter] = useState<StatusFilter>('all')
  const [extra, setExtra] = useState<ExtraFilter>(null)
  const [q, setQ] = useState('')
  const [server, setServer] = useState<SavedScenario[]>([])
  const [legacy, setLegacy] = useState<SavedScenario[]>(loadLegacy)
  const [archive, setArchive] = useState<ApiCalculation | null>(null)
  const [scenarioReload, setScenarioReload] = useState(0)
  const [scenarioResult, setScenarioResult] = useState<Loaded<null>>({
    key: '',
  })
  const [scnActive, setScnActive] = useState<string | null>(null)
  const [day, setDayState] = useState(DEFAULT_DAY)
  const [appliedDay, setAppliedDay] = useState(DEFAULT_DAY)
  const [reload, setReload] = useState(0)
  const [slice, setSlice] = useState<Loaded<Slice>>({ key: '' })
  const [detailR, setDetailR] = useState<Loaded<Shipment>>({ key: '' })
  const [calcR, setCalcR] = useState<Loaded<ApiCalculation>>({ key: '' })
  const [forecastR, setForecastR] = useState<Loaded<ApiShipmentForecast>>({
    key: '',
  })
  const [sort, setSortState] = useState<[SortKey, 1 | -1]>(['st', 1])
  const [toast, setToast] = useState<ReactNode>(null)
  const [toastOn, setToastOn] = useState(false)
  const toastTimer = useRef<number>(undefined)
  const asOf = dayToIso(appliedDay)
  const sliceKey = `${asOf}|${reload}`
  const selKey = sel ? `${sel}|${asOf}|${reload}` : ''

  useEffect(() => () => window.clearTimeout(toastTimer.current), [])

  const showToast = useCallback((node: ReactNode) => {
    setToast(node)
    setToastOn(true)
    window.clearTimeout(toastTimer.current)
    toastTimer.current = window.setTimeout(() => setToastOn(false), 3000)
  }, [])

  const scenarioKey = `${sliceKey}|${scenarioReload}`
  useEffect(() => {
    const ctrl = new AbortController()
    api
      .scenarios(ctrl.signal)
      .then((rows) => {
        if (ctrl.signal.aborted) return
        setServer(rows.map(fromApi))
        setScenarioResult({ key: scenarioKey })
      })
      .catch((e) => {
        if (!ctrl.signal.aborted)
          setScenarioResult({ key: scenarioKey, error: message(e) })
      })
    return () => ctrl.abort()
  }, [scenarioKey])

  // срез: сеть, поставки, ряд глубины для шкалы — один и тот же as_of для карты, таблицы и KPI
  useEffect(() => {
    const ctrl = new AbortController()
    const key = sliceKey
    Promise.all([
      api.network(CORRIDOR, ctrl.signal),
      api.shipments(CORRIDOR, asOf, ctrl.signal),
      api.forecast(CORRIDOR, LIMITING_SEGMENT, asOf, ctrl.signal),
    ])
      .then(([net, items, fc]) => {
        setSlice({
          key,
          value: {
            geo: toGeo(net),
            all: items.map((x) => toShipment(x)),
            corridorForecast: fc,
          },
        })
      })
      .catch((e) => {
        if (!aborted(e))
          setSlice((p) => ({ key, value: p.value, error: message(e) }))
      })
    return () => ctrl.abort()
  }, [asOf, sliceKey])

  // выбранная поставка: карточка, прогноз и расчёт на тот же срез; устаревшие ответы отменяются
  useEffect(() => {
    if (!sel) return
    const ctrl = new AbortController()
    const key = selKey
    const fail = (set: (r: Loaded<never>) => void) => (e: unknown) => {
      if (!aborted(e)) set({ key, error: message(e) })
    }
    api
      .shipment(sel, asOf, ctrl.signal)
      .then((d) => setDetailR({ key, value: toShipment(d) }))
      .catch(fail(setDetailR))
    api
      .shipmentForecast(sel, asOf, ctrl.signal)
      .then((f) => setForecastR({ key, value: f }))
      .catch(fail(setForecastR))
    if (!archive)
      api
        .calculate(sel, asOf, ctrl.signal)
        .then((c) => setCalcR({ key, value: c }))
        .catch(fail(setCalcR))
    return () => ctrl.abort()
  }, [sel, asOf, selKey, archive])

  const state = <T,>(r: Loaded<T>): Async =>
    !selKey ? 'idle' : r.key !== selKey ? 'loading' : r.error ? 'error' : 'ok'
  const detailState = state(detailR)
  const calcState = archive ? 'ok' : state(calcR)
  const forecastState = state(forecastR)
  const detail = detailState === 'ok' ? detailR.value : undefined
  const calc = archive ?? (calcState === 'ok' ? (calcR.value ?? null) : null)
  const forecast = forecastState === 'ok' ? (forecastR.value ?? null) : null
  const all = useMemo(() => slice.value?.all ?? [], [slice.value])
  const geo = slice.value?.geo ?? null
  const corridorForecast = slice.value?.corridorForecast ?? null
  const error = slice.key === sliceKey ? (slice.error ?? null) : null
  const st: LoadState =
    slice.key !== sliceKey
      ? slice.value
        ? 'calc'
        : 'loading'
      : slice.error
        ? 'srcerr'
        : day !== appliedDay
          ? 'stale'
          : 'ok'

  const shipment = useMemo(
    () => detail ?? all.find((s) => s.id === sel),
    [detail, all, sel],
  )
  const variants = useMemo<Variant[] | undefined>(
    () =>
      calc && calc.shipment_id === sel && calc.result_status === 'alternatives'
        ? calc.variants.map(toVariant)
        : undefined,
    [calc, sel],
  )

  const visible = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return all.filter((s) => {
      if (filter === 'att' && !isAttention(s)) return false
      if (extra === 'fuel' && !(s.g === 'Топливо' || s.g === 'Уголь'))
        return false
      if (extra === 'cat1' && s.cat !== 1) return false
      if (filter === 'nd' && s.st !== 'no_data') return false
      return (
        !needle ||
        `${s.id} ${s.cargo} ${s.toName ?? ''}`.toLowerCase().includes(needle)
      )
    })
  }, [all, filter, extra, q])

  const select = useCallback((id: string | null, tab?: PanelTab) => {
    setArchive(null)
    setSel(id)
    if (id) setPtab(tab ?? 'card')
    setView('map')
  }, [])

  const currentVariant = useCallback(
    (s: Shipment): Variant | undefined => {
      if (s.id !== sel || !variants) return undefined
      return (
        variants.find((v) => v.id === vsel[s.id]) ??
        variants.find((v) => !v.base)
      )
    },
    [vsel, sel, variants],
  )

  const saveScenario = useCallback(
    (s: Shipment) => {
      const v = currentVariant(s)
      if (!v || v.base || !calc) return
      api
        .saveScenario(calc.id, v.id)
        .then((x) => {
          const item = fromApi(x)
          setServer((p) => [item, ...p.filter((y) => y.id !== item.id)])
          setScenarioReload((n) => n + 1)
          setScnActive(item.id)
          showToast(
            <>
              <Icon name="check" /> Сценарий «{item.name}» сохранён
            </>,
          )
        })
        .catch((e) => showToast(`Не сохранено: ${message(e)}`))
    },
    [currentVariant, calc, showToast],
  )

  const removeScenario = useCallback(
    (id: string) => {
      if (id.startsWith('local:')) {
        dropLegacy(id)
        setLegacy((p) => p.filter((x) => x.id !== id))
        setScnActive(null)
        showToast('Локальная запись удалена')
        return
      }
      api
        .deleteScenario(id)
        .then(() => {
          setScenarioReload((n) => n + 1)
          setServer((p) => p.filter((x) => x.id !== id))
          setScnActive(null)
          showToast('Сценарий удалён, действует исходный план')
        })
        .catch((e) => showToast(`Не удалено: ${message(e)}`))
    },
    [showToast],
  )

  const demoState = useCallback(
    (s: DemoState) =>
      select(
        s === 'nodata' ? 'NH-025' : 'NH-021',
        s === 'nodata' ? 'card' : 'vars',
      ),
    [select],
  )

  const recalc = useCallback(() => {
    setArchive(null)
    setAppliedDay(day)
    if (day === appliedDay) setReload((n) => n + 1)
    showToast(`Пересчёт на срез ${dm(dayToIso(day))}`)
  }, [day, appliedDay, showToast])

  const saved = useMemo(() => [...server, ...legacy], [server, legacy])

  const value: AppController = {
    view,
    setView,
    sel,
    ptab,
    setPtab,
    vsel,
    chooseVariant: (shipmentId, variantId) =>
      setVsel((p) => ({ ...p, [shipmentId]: variantId })),
    filter,
    setFilter,
    extra,
    toggleExtra: (x) => setExtra((p) => (p === x ? null : x)),
    q,
    setQ,
    resetFilters: () => {
      setFilter('all')
      setExtra(null)
      setQ('')
    },
    saved,
    scenarioState:
      scenarioResult.key !== scenarioKey
        ? 'loading'
        : scenarioResult.error
          ? 'error'
          : 'ok',
    retryScenarios: () => setScenarioReload((n) => n + 1),
    openScenario: (calculation, variantId) => {
      const d = dayOf(calculation.as_of)
      if (!Number.isInteger(d) || d < 0 || d > MAX_DAY) {
        showToast('Дата сценария за пределами шкалы навигации')
        return
      }
      setDayState(d)
      setAppliedDay(d)
      setArchive(calculation)
      setSel(calculation.shipment_id)
      setVsel((p) => ({ ...p, [calculation.shipment_id]: variantId }))
      setPtab('vars')
      setView('map')
    },
    scnActive,
    setScnActive,
    day,
    setDay: setDayState,
    asOf,
    st,
    error,
    retry: () => setReload((n) => n + 1),
    sort,
    setSort: (k) =>
      setSortState((p) => [k, p[0] === k ? (p[1] === 1 ? -1 : 1) : 1]),
    all,
    geo,
    visible,
    select,
    shipment,
    detailState,
    calc,
    calcState,
    variants,
    forecast,
    forecastState,
    corridorForecast,
    currentVariant,
    saveScenario,
    removeScenario,
    demoState,
    recalc,
    toast,
    toastOn,
    showToast,
  }

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
