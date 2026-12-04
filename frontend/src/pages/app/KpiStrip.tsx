import { Icon } from '@/components/Icon/Icon'
import type { Shipment } from '@/types/northay'
import { formatTons, isAtRisk } from '@/utils/northay'
import type { CalcState, Filters } from './filters'
import styles from './App.module.css'

interface KpiStripProps {
  shipments: Shipment[]
  filters: Filters
  onFilter: (status: Filters['status']) => void
  calc: CalcState
  onRecalc: () => void
}

export function KpiStrip({
  shipments,
  filters,
  onFilter,
  calc,
  onRecalc,
}: KpiStripProps) {
  const atRisk = shipments.filter((s) => isAtRisk(s.status))
  const tons = atRisk.reduce((sum, s) => sum + s.volume, 0)
  const points = new Set(atRisk.map((s) => s.destinationId)).size
  const noData = shipments.filter((s) => s.status === 'no_data').length

  const kpis = [
    {
      key: 'attention' as const,
      value: String(atRisk.length),
      label: 'поставок под риском',
      tone: 'warn',
    },
    {
      key: 'attention' as const,
      value: formatTons(tons),
      label: 'грузов под риском',
      tone: 'warn',
    },
    {
      key: 'attention' as const,
      value: String(points),
      label: 'пунктов требуют внимания',
      tone: 'warn',
    },
    {
      key: 'no_data' as const,
      value: String(noData),
      label: 'без свежих данных',
      tone: 'none',
    },
  ]

  return (
    <div className={styles.kpiStrip}>
      <ul className={styles.kpis}>
        {kpis.map((k, i) => {
          const active = filters.status === k.key
          return (
            <li key={i}>
              <button
                type="button"
                className={`${styles.kpi} ${styles[`kpi_${k.tone}`]} ${active ? styles.kpiActive : ''}`}
                aria-pressed={active}
                onClick={() => onFilter(k.key)}
                title={active ? 'Сбросить выборку' : 'Показать эти поставки'}
              >
                <strong>{calc === 'loading' ? '…' : k.value}</strong>
                <span>{k.label}</span>
              </button>
            </li>
          )
        })}
      </ul>

      <div className={styles.calcState} aria-live="polite">
        {calc === 'stale' && (
          <div className={styles.stale}>
            <Icon name="refresh" size={16} />
            <span>Дата изменена — результат требует пересчёта</span>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={onRecalc}
            >
              Пересчитать
            </button>
          </div>
        )}
        {calc === 'calculating' && (
          <div className={styles.calculating}>
            <span className={styles.spinner} aria-hidden="true" />
            Выполняется расчёт прогноза и вариантов…
          </div>
        )}
        {(calc === 'ready' || calc === 'loading') && (
          <p className={styles.freshness}>
            <Icon name="clock" size={15} />
            Гидроданные: 05.08.2026, 06:00 · Отметки перевозчиков: частично
          </p>
        )}
      </div>
    </div>
  )
}
