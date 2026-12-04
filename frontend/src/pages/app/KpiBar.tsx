import { SH } from '@/data/northway'
import { fmt } from '@/lib/format'
import { isAttention, useApp } from './appContext'
import type { StatusFilter } from './appContext'

export function KpiBar() {
  const { filter, setFilter, sel, st } = useApp()
  const attention = SH.filter(isAttention)
  const tons = attention.reduce((sum, s) => sum + s.v, 0)
  const points = new Set(attention.map((s) => s.to)).size
  const items: [StatusFilter, string | number, string, string][] = [
    ['att', attention.length, 'под угрозой', '#F5A524'],
    ['att', fmt(tons) + ' т', 'грузов', '#F5A524'],
    ['att', points, 'пункта', '#E0393F'],
    [
      'nd',
      SH.filter((s) => s.st === 'no_data').length,
      'без данных',
      '#97A1B0',
    ],
  ]
  return (
    <div className={`kpi-bar ${sel ? '' : 'wide'}`}>
      {st !== 'loading' &&
        items.map(([f, value, label, color]) => (
          <button
            key={label}
            className="kpi"
            aria-pressed={filter === f}
            onClick={() => setFilter(filter === f ? 'all' : f)}
          >
            <span className="dot" style={{ background: color }}></span>
            <b className="tnum">{value}</b>
            {label}
          </button>
        ))}
    </div>
  )
}
