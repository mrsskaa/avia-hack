import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Icon } from '@/components/Icon'
import { N, SH, VARS } from '@/data/northway'
import type { Shipment, Variant } from '@/data/northway'
import { Ctx, DEFAULT_DAY, isAttention } from './appContext'
import type {
  AppController,
  DemoState,
  ExtraFilter,
  LoadState,
  PanelTab,
  SavedScenario,
  SortKey,
  StatusFilter,
  View,
} from './appContext'

const STORAGE_KEY = 'northway:scn'

function loadSaved(): SavedScenario[] {
  try {
    return JSON.parse(
      localStorage.getItem(STORAGE_KEY) ?? '[]',
    ) as SavedScenario[]
  } catch {
    return []
  }
}

function persistSaved(items: SavedScenario[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items))
  } catch {
    /* хранилище недоступно */
  }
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
  const [saved, setSaved] = useState<SavedScenario[]>(loadSaved)
  const [scnActive, setScnActive] = useState<string | null>(null)
  const [day, setDay] = useState(DEFAULT_DAY)
  const [st, setSt] = useState<LoadState>('ok')
  const [sort, setSortState] = useState<[SortKey, 1 | -1]>(['st', 1])
  const [toast, setToast] = useState<ReactNode>(null)
  const [toastOn, setToastOn] = useState(false)
  const toastTimer = useRef<number>(undefined)
  const timers = useRef<number[]>([])

  useEffect(() => {
    const pending = timers.current
    return () => {
      pending.forEach((t) => window.clearTimeout(t))
      window.clearTimeout(toastTimer.current)
    }
  }, [])

  const later = useCallback((fn: () => void, ms: number) => {
    timers.current.push(window.setTimeout(fn, ms))
  }, [])

  const showToast = useCallback((node: ReactNode) => {
    setToast(node)
    setToastOn(true)
    window.clearTimeout(toastTimer.current)
    toastTimer.current = window.setTimeout(() => setToastOn(false), 3000)
  }, [])

  const visible = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return SH.filter((s) => {
      if (filter === 'att' && !isAttention(s)) return false
      if (extra === 'fuel' && !(s.g === 'Топливо' || s.g === 'Уголь'))
        return false
      if (extra === 'cat1' && s.cat !== 1) return false
      if (filter === 'nd' && s.st !== 'no_data') return false
      return (
        !needle ||
        `${s.id} ${s.cargo} ${N[s.to].n}`.toLowerCase().includes(needle)
      )
    })
  }, [filter, extra, q])

  const select = useCallback((id: string | null, tab?: PanelTab) => {
    setSel(id)
    if (id) setPtab(tab ?? 'card')
    setView('map')
  }, [])

  const currentVariant = useCallback(
    (s: Shipment): Variant | undefined => {
      const vs = VARS[s.id]
      if (!vs) return undefined
      return vs.find((v) => v.id === vsel[s.id]) ?? vs.find((v) => !v.base)
    },
    [vsel],
  )

  const saveScenario = useCallback(
    (s: Shipment) => {
      const v = currentVariant(s)
      if (!v || v.base) return
      const now = new Date()
      const item: SavedScenario = {
        id: `${s.id}-${v.id}`,
        s: s.id,
        v: v.id,
        name: `${s.id} · ${v.t}`,
        at:
          now.toLocaleDateString('ru-RU') +
          ', ' +
          now.toLocaleTimeString('ru-RU', {
            hour: '2-digit',
            minute: '2-digit',
          }),
      }
      const next = [item, ...saved.filter((x) => x.id !== item.id)]
      setSaved(next)
      persistSaved(next)
      setScnActive(item.id)
      showToast(
        <>
          <Icon name="check" /> Сценарий «{item.name}» сохранён
        </>,
      )
    },
    [currentVariant, saved, showToast],
  )

  const removeScenario = useCallback(
    (id: string) => {
      const next = saved.filter((x) => x.id !== id)
      setSaved(next)
      persistSaved(next)
      setScnActive(null)
      showToast('Сценарий удалён, действует исходный план')
    },
    [saved, showToast],
  )

  const demoState = useCallback(
    (s: DemoState) => {
      if (s === 'loading') {
        setSt('loading')
        later(() => setSt('ok'), 1400)
      } else if (s === 'calc') {
        setSt('calc')
        later(() => setSt('ok'), 1400)
      } else if (s === 'srcerr') {
        setSt('srcerr')
      } else if (s === 'nodata') {
        setSt('ok')
        select('NH-025', 'card')
      } else if (s === 'noalt') {
        setSt('ok')
        select('NH-021', 'vars')
      } else {
        setSt('ok')
        setDay(DEFAULT_DAY)
      }
    },
    [later, select],
  )

  const recalc = useCallback(() => {
    setSt('calc')
    later(() => {
      setDay(DEFAULT_DAY)
      setSt('ok')
      showToast('Пересчёт выполнен. В демо доступен срез на 05.08')
    }, 1300)
  }, [later, showToast])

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
    scnActive,
    setScnActive,
    day,
    setDay: (d) => {
      setDay(d)
      setSt(d === DEFAULT_DAY ? 'ok' : 'stale')
    },
    st,
    sort,
    setSort: (k) =>
      setSortState((p) => [k, p[0] === k ? (p[1] === 1 ? -1 : 1) : 1]),
    visible,
    select,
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
