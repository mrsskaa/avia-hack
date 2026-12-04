import { Icon } from '@/components/Icon'
import { SH, VARS } from '@/data/northway'
import { fmt, mln } from '@/lib/format'
import { RouteMap } from '@/map/RouteMap'
import type { PaintOptions } from '@/map/paint'
import { useApp } from './appContext'

const MINI: Omit<PaintOptions, 'sel' | 'list' | 'alt'> = {
  badges: false,
  winter: false,
  compact: true,
  fit: 'sel',
  pad: { tl: [20, 20], br: [20, 20] },
}

export function ScenariosView() {
  const {
    saved,
    scnActive,
    setScnActive,
    select,
    chooseVariant,
    removeScenario,
  } = useApp()

  if (!saved.length) {
    return (
      <div className="page">
        <div
          style={{ maxWidth: 520, margin: '12vh auto 0', textAlign: 'center' }}
        >
          <div
            className="overlay-c"
            style={{
              position: 'static',
              transform: 'none',
              width: 'auto',
              padding: 0,
            }}
          >
            <div className="si2" style={{ margin: '0 auto' }}>
              <Icon name="flask" />
            </div>
            <h3>Сохранённых сценариев пока нет</h3>
            <p>
              Откройте проблемную поставку, выберите вариант корректировки и
              сохраните его. Здесь появится сравнение с исходным планом.
            </p>
            <button
              className="btn btn-primary"
              style={{ marginTop: 20 }}
              onClick={() => select('NH-014', 'vars')}
            >
              Разобрать NH-014{' '}
              <span className="arr">
                <Icon name="right" />
              </span>
            </button>
          </div>
        </div>
      </div>
    )
  }

  const cur = saved.find((x) => x.id === scnActive) ?? saved[0]
  const s = SH.find((x) => x.id === cur.s)
  const vs = s ? VARS[s.id] : undefined
  const v = vs?.find((x) => x.id === cur.v)
  if (!s || !vs || !v) return null
  const b = vs[0]
  const max = Math.max(b.c, v.c) * 1.12
  const rows: [string, string, string][] = [
    ['Срок доставки', b.d, v.d],
    [
      'Доставлено в навигацию',
      fmt(b.water) + ' т (прогноз)',
      fmt(v.water) + ' т',
    ],
    ['Объём и загрузка', b.vol, v.vol],
    ['Доп. транспорт', '—', v.res],
    ['Затронуто поставок', '1', v.aff ? '2' : '1'],
    ['Оставшиеся риски', b.lim[0], v.lim[0]],
  ]

  return (
    <div className="page">
      <div className="page-h">
        <div>
          <h1>Сценарии</h1>
          <p>
            Исходный план и выбранный вариант при одинаковых исходных условиях:
            прогноз на 05.08.2026
          </p>
        </div>
      </div>
      <div className="sc-grid">
        <div className="sc-list">
          {saved.map((x) => (
            <button
              key={x.id}
              className="sc-it"
              aria-current={x.id === cur.id}
              onClick={() => setScnActive(x.id)}
            >
              <b>{x.name}</b>
              <span>Сохранён {x.at}</span>
            </button>
          ))}
        </div>
        <div className="sc-main">
          <div className="sc-hero">
            <div className="sc-col">
              <h3>Исходный план</h3>
              <div className="big bad tnum">{b.d}</div>
              <div className="mm">
                <RouteMap options={{ ...MINI, sel: s.id, list: [s] }} />
              </div>
            </div>
            <div className="sc-arr">
              <Icon name="right" />
            </div>
            <div className="sc-col good">
              <h3>
                Сценарий · {v.t}{' '}
                <span className="demo-tag" style={{ marginLeft: 6 }}>
                  модельный маршрут
                </span>
              </h3>
              <div className="big tnum" style={{ color: 'var(--blue-ink)' }}>
                {v.d}
              </div>
              <div className="mm">
                <RouteMap
                  options={{ ...MINI, sel: s.id, list: [s], alt: v.seg }}
                />
              </div>
            </div>
          </div>
          <div className="barc">
            <h4 style={{ fontSize: 15 }}>Стоимость, млн ₽ · одна шкала</h4>
            <div className="br">
              <span>Исходный план</span>
              <div className="tk">
                <i style={{ width: `${(b.c / max) * 100}%` }}></i>
              </div>
              <b className="tnum">{mln(b.c)}</b>
            </div>
            <div className="br">
              <span>Сценарий</span>
              <div className="tk">
                <i className="s" style={{ width: `${(v.c / max) * 100}%` }}></i>
              </div>
              <b className="tnum">{mln(v.c)}</b>
            </div>
            <p className="note" style={{ marginTop: 12 }}>
              В исходный план не включены затраты на вынужденный зимник или
              авиацию при срыве — они не рассчитаны.
            </p>
          </div>
          <table className="cmp-t">
            <thead>
              <tr>
                <th>Показатель</th>
                <th>Исходный план</th>
                <th>Сценарий</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(([label, a, c]) => (
                <tr key={label}>
                  <th>{label}</th>
                  <td>{a}</td>
                  <td className={a !== c ? 'ch' : ''}>{c}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {v.aff && (
            <div className="var" style={{ cursor: 'default' }}>
              <div className="aff" style={{ margin: 0 }}>
                <Icon name="alert" />
                Ухудшение для другой поставки: {v.aff}
              </div>
            </div>
          )}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <button
              className="btn btn-primary btn-sm"
              onClick={() => {
                chooseVariant(s.id, v.id)
                select(s.id, 'vars')
              }}
            >
              Открыть на карте
            </button>
            <button
              className="btn btn-outline btn-sm"
              onClick={() => removeScenario(cur.id)}
            >
              <Icon name="left" /> Вернуться к исходному плану
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
