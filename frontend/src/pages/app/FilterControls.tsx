import type { CargoGroup, ShipmentStatus, TransportMode } from '@/types/northay'
import { MODE_LABEL, STATUS_META } from '@/utils/northay'
import { EMPTY_FILTERS, activeFilterCount, type Filters } from './filters'
import styles from './App.module.css'

const GROUPS: CargoGroup[] = [
  'Топливо',
  'Уголь',
  'Продукты',
  'Медикаменты',
  'Стройматериалы',
]
const STATUSES = Object.keys(STATUS_META) as ShipmentStatus[]
const MODES: TransportMode[] = ['river', 'sea', 'air', 'winter_road']

interface FilterControlsProps {
  filters: Filters
  onChange: (f: Filters) => void
  layout?: 'stack' | 'row'
}

export function FilterControls({
  filters,
  onChange,
  layout = 'stack',
}: FilterControlsProps) {
  const count = activeFilterCount(filters)
  return (
    <div
      className={`${styles.filters} ${layout === 'row' ? styles.filtersRow : ''}`}
    >
      <label className={styles.field}>
        <span>Категория груза</span>
        <select
          value={filters.group}
          onChange={(e) =>
            onChange({ ...filters, group: e.target.value as Filters['group'] })
          }
        >
          <option value="all">Все грузы</option>
          {GROUPS.map((g) => (
            <option key={g} value={g}>
              {g}
            </option>
          ))}
        </select>
      </label>
      <label className={styles.field}>
        <span>Статус</span>
        <select
          value={filters.status}
          onChange={(e) =>
            onChange({
              ...filters,
              status: e.target.value as Filters['status'],
            })
          }
        >
          <option value="all">Все статусы</option>
          <option value="attention">Требуют внимания</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {STATUS_META[s].label}
            </option>
          ))}
        </select>
      </label>
      <label className={styles.field}>
        <span>Вид транспорта</span>
        <select
          value={filters.transport}
          onChange={(e) =>
            onChange({
              ...filters,
              transport: e.target.value as Filters['transport'],
            })
          }
        >
          <option value="all">Любой</option>
          {MODES.map((m) => (
            <option key={m} value={m}>
              {MODE_LABEL[m]}
            </option>
          ))}
        </select>
      </label>
      {count > 0 && (
        <button
          type="button"
          className={`btn btn-ghost btn-sm ${styles.reset}`}
          onClick={() => onChange({ ...EMPTY_FILTERS, search: filters.search })}
        >
          Сбросить фильтры ({count})
        </button>
      )}
    </div>
  )
}
