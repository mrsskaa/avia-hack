import { ORDER } from '@/data/northway'
import type { Shipment } from '@/data/northway'
import { fmt } from '@/lib/format'
import { Icon } from '@/components/Icon'
import { useApp } from './appContext'
import type { SortKey, StatusFilter } from './appContext'
import { StatusBadge } from './StatusBadge'

const COLS: [SortKey, string][] = [
  ['id', 'Поставка'],
  ['cargo', 'Груз'],
  ['v', 'Объём'],
  ['to', 'Назначение'],
  ['mode', 'Транспорт'],
  ['plan', 'План'],
  ['fc', 'Прогноз'],
  ['st', 'Статус'],
]
const STATUS_CHIPS: [StatusFilter, string][] = [
  ['all', 'Все'],
  ['att', 'Требуют внимания'],
  ['nd', 'Нет данных'],
]
const EXTRA_CHIPS = [
  ['fuel', 'Топливо и уголь'],
  ['cat1', '1-я категория'],
] as const

function sortValue(s: Shipment, key: SortKey): string | number {
  if (key === 'st') return ORDER[s.st]
  if (key === 'to') return s.toName ?? s.to
  if (key === 'plan') return s.due ?? s.plan.split('.').reverse().join('')
  return s[key]
}

export function TableView() {
  const {
    visible,
    filter,
    setFilter,
    extra,
    toggleExtra,
    q,
    setQ,
    sort,
    setSort,
    select,
    all,
    asOf,
  } = useApp()
  const [key, dir] = sort
  const rows = [...visible].sort((a, b) => {
    const va = sortValue(a, key)
    const vb = sortValue(b, key)
    return (va > vb ? 1 : va < vb ? -1 : 0) * dir
  })

  return (
    <div className="page">
      <div className="page-h">
        <div>
          <h1>Поставки</h1>
          <p>
            Тот же срез, что на карте · {rows.length} из {all.length} · срез на{' '}
            {asOf.split('-').reverse().join('.')}, бассейн Яны
          </p>
        </div>
        <label
          className="search"
          style={{ width: 320, margin: 0, background: 'var(--panel)' }}
        >
          <Icon name="search" />
          <input
            placeholder="Поиск"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>
      </div>
      <div className="fchips" style={{ marginBottom: 16 }}>
        {STATUS_CHIPS.map(([f, label]) => (
          <button
            key={f}
            className="fc"
            aria-pressed={filter === f}
            onClick={() => setFilter(f)}
          >
            {label}
          </button>
        ))}
        <span
          style={{ width: 1, background: 'var(--line)', margin: '0 6px' }}
        ></span>
        {EXTRA_CHIPS.map(([f, label]) => (
          <button
            key={f}
            className="fc"
            aria-pressed={extra === f}
            onClick={() => toggleExtra(f)}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="tcard">
        <table className="tb">
          <thead>
            <tr>
              {COLS.map(([c, label]) => (
                <th
                  key={c}
                  aria-sort={
                    key === c
                      ? dir > 0
                        ? 'ascending'
                        : 'descending'
                      : undefined
                  }
                  onClick={() => setSort(c)}
                >
                  {label}
                  <span className="ar">{key === c && dir < 0 ? '↑' : '↓'}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((s) => (
              <tr
                key={s.id}
                className="row"
                tabIndex={0}
                onClick={() => select(s.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') select(s.id)
                }}
              >
                <td className="id">{s.id}</td>
                <td className="cg">
                  {s.cargo}
                  <small>{s.cat}-я категория</small>
                </td>
                <td className="tnum" data-label="Объём">
                  {fmt(s.v)} т
                </td>
                <td data-label="Куда">{s.toName}</td>
                <td data-label="Транспорт">
                  {s.mode}
                  <small>{s.tr}</small>
                </td>
                <td className="tnum" data-label="План">
                  {s.plan}
                </td>
                <td className="tnum" data-label="Прогноз">
                  {s.fc}
                </td>
                <td className="st">
                  <StatusBadge status={s.st} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && (
          <div className="empty" style={{ margin: 16 }}>
            <b>Ничего не найдено</b>Измените фильтр или поиск.
          </div>
        )}
      </div>
    </div>
  )
}
