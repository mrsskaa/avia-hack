import { useState } from 'react'
import { Icon } from '@/components/Icon/Icon'
import { StatusBadge } from '@/components/StatusBadge/StatusBadge'
import type { Shipment } from '@/types/northay'
import { MODE_LABEL, formatDate, formatTons, nodeById } from '@/utils/northay'
import { FilterControls } from './FilterControls'
import { EMPTY_FILTERS, type Filters } from './filters'
import styles from './App.module.css'

type SortKey =
  | 'id'
  | 'cargo'
  | 'volume'
  | 'dest'
  | 'transport'
  | 'planned'
  | 'forecast'
  | 'status'

const COLUMNS: { key: SortKey; label: string }[] = [
  { key: 'id', label: 'Поставка' },
  { key: 'cargo', label: 'Груз' },
  { key: 'volume', label: 'Объём' },
  { key: 'dest', label: 'Назначение' },
  { key: 'transport', label: 'Транспорт' },
  { key: 'planned', label: 'Плановая дата' },
  { key: 'forecast', label: 'Прогноз' },
  { key: 'status', label: 'Статус' },
]

const STATUS_ORDER = {
  delayed: 0,
  risk: 1,
  no_data: 2,
  on_track: 3,
  delivered: 4,
}

function value(s: Shipment, k: SortKey): string | number {
  switch (k) {
    case 'id':
      return s.id
    case 'cargo':
      return s.cargo
    case 'volume':
      return s.volume
    case 'dest':
      return nodeById(s.destinationId)?.name ?? ''
    case 'transport':
      return MODE_LABEL[s.transport]
    case 'planned':
      return s.plannedDate
    case 'forecast':
      return s.forecast.date ?? '9999'
    case 'status':
      return STATUS_ORDER[s.status]
  }
}

interface ShipmentsTableProps {
  shipments: Shipment[]
  filters: Filters
  onFilters: (f: Filters) => void
  onOpen: (id: string) => void
}

export function ShipmentsTable({
  shipments,
  filters,
  onFilters,
  onOpen,
}: ShipmentsTableProps) {
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({
    key: 'status',
    dir: 1,
  })

  const rows = [...shipments].sort((a, b) => {
    const va = value(a, sort.key)
    const vb = value(b, sort.key)
    return (va > vb ? 1 : va < vb ? -1 : 0) * sort.dir
  })

  const toggle = (key: SortKey) =>
    setSort((s) =>
      s.key === key ? { key, dir: s.dir === 1 ? -1 : 1 } : { key, dir: 1 },
    )

  return (
    <section className={styles.tableView} aria-labelledby="table-title">
      <div className={styles.tableHead}>
        <div>
          <h1 id="table-title" className={styles.viewTitle}>
            Поставки
          </h1>
          <p className={styles.note}>
            Тот же набор данных, что и на карте · {rows.length} из 8
          </p>
        </div>
        <label className={`${styles.search} ${styles.searchWide}`}>
          <Icon name="search" size={18} />
          <span className="visually-hidden">Поиск поставки</span>
          <input
            type="search"
            placeholder="Поставка или груз"
            value={filters.search}
            onChange={(e) => onFilters({ ...filters, search: e.target.value })}
          />
        </label>
      </div>

      <FilterControls filters={filters} onChange={onFilters} layout="row" />

      <div className={styles.tableCard}>
        <table className={styles.table}>
          <thead>
            <tr>
              {COLUMNS.map((c) => (
                <th
                  key={c.key}
                  scope="col"
                  aria-sort={
                    sort.key === c.key
                      ? sort.dir === 1
                        ? 'ascending'
                        : 'descending'
                      : 'none'
                  }
                >
                  <button
                    type="button"
                    onClick={() => toggle(c.key)}
                    className={styles.sortBtn}
                  >
                    {c.label}
                    <Icon
                      name="chevronDown"
                      size={14}
                      className={`${styles.sortIcon} ${sort.key === c.key ? styles.sortOn : ''} ${
                        sort.key === c.key && sort.dir === -1
                          ? styles.sortDesc
                          : ''
                      }`}
                    />
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((s) => (
              <tr
                key={s.id}
                tabIndex={0}
                className={styles.row}
                onClick={() => onOpen(s.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') onOpen(s.id)
                }}
                aria-label={`Открыть ${s.id} на карте`}
              >
                <td className={styles.cellId}>{s.id}</td>
                <td>
                  {s.cargo}
                  <span className={styles.cellSub}>
                    {s.category}-я категория
                  </span>
                </td>
                <td className={styles.num}>{formatTons(s.volume)}</td>
                <td>{nodeById(s.destinationId)?.name}</td>
                <td>{MODE_LABEL[s.transport]}</td>
                <td className={styles.num}>{formatDate(s.plannedDate)}</td>
                <td>
                  <span className={styles.num}>
                    {s.forecast.date ? formatDate(s.forecast.date) : '—'}
                  </span>
                  <span className={styles.cellSub}>{s.forecast.note}</span>
                </td>
                <td>
                  <StatusBadge status={s.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && (
          <div className={styles.emptyState}>
            <p>Нет поставок с такими условиями.</p>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onFilters(EMPTY_FILTERS)}
            >
              Сбросить фильтры и поиск
            </button>
          </div>
        )}
      </div>
    </section>
  )
}
