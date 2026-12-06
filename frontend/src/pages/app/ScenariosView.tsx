import { useEffect, useState } from 'react'
import { Icon } from '@/components/Icon'
import { api } from '@/api/client'
import { toVariant } from '@/api/adapter'
import type { ApiCalculation } from '@/api/types'
import { dm, fmt, mln } from '@/lib/format'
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
    openScenario,
    scenarioState,
    retryScenarios,
    removeScenario,
    all,
    geo,
  } = useApp()
  const cur = saved.find((x) => x.id === scnActive) ?? saved[0]
  const [calc, setCalc] = useState<ApiCalculation | null>(null)
  const [state, setState] = useState<'loading' | 'ok' | 'error'>('loading')
  const calcId = cur?.calculationId

  useEffect(() => {
    if (!calcId) return
    const ctrl = new AbortController()
    setState('loading')
    api
      .calculation(calcId, ctrl.signal)
      .then((c) => {
        setCalc(c)
        setState('ok')
      })
      .catch((e) => (e as Error).name !== 'AbortError' && setState('error'))
    return () => ctrl.abort()
  }, [calcId])

  const notice =
    scenarioState === 'error' ? (
      <div className="callout" role="alert">
        {saved.length
          ? 'Не удалось обновить сценарии. Показан последний доступный список.'
          : 'Не удалось загрузить сохранённые сценарии.'}{' '}
        <button className="btn btn-outline btn-sm" onClick={retryScenarios}>
          Повторить
        </button>
      </div>
    ) : null
  if (!saved.length && scenarioState !== 'ok') {
    return (
      <div className="page">
        {notice ?? <p role="status">Загружаем сценарии…</p>}
      </div>
    )
  }
  if (!saved.length) {
    return (
      <div className="page">
        {notice}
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

  const list = (
    <div className="sc-list">
      {saved.map((x) => (
        <button
          key={x.id}
          className="sc-it"
          aria-current={x.id === cur.id}
          onClick={() => setScnActive(x.id)}
        >
          <b>{x.name}</b>
          <span>
            {x.local
              ? 'Локальная запись браузера'
              : `Срез ${dm(x.asOf)} · сохранён ${x.at}`}
          </span>
        </button>
      ))}
    </div>
  )
  const s = all.find((x) => x.id === cur.s)
  const apiBase = calc?.variants.find((x) => x.is_base)
  const apiVar = calc?.variants.find((x) => x.id === cur.v)
  if (
    cur.local ||
    !s ||
    state !== 'ok' ||
    !calc ||
    calc.id !== calcId ||
    !apiBase ||
    !apiVar
  ) {
    return (
      <div className="page">
        {notice}
        <div className="page-h">
          <div>
            <h1>Сценарии</h1>
            <p>Сохранённые варианты хранятся на сервере Northway</p>
          </div>
        </div>
        <div className="sc-grid">
          {list}
          <div className="sc-main">
            {cur.local ? (
              <div className="empty">
                <b>Локальная запись</b>
                Сохранена в браузере до подключения сервера. Сопоставить её с
                серверным расчётом нельзя: пересчитайте поставку и сохраните
                вариант заново.
                <br />
                <button
                  className="btn btn-outline btn-sm"
                  style={{ marginTop: 12 }}
                  onClick={() => removeScenario(cur.id)}
                >
                  Удалить локальную запись
                </button>
              </div>
            ) : state === 'error' ? (
              <div className="empty bad">
                <b>Расчёт сценария не загрузился</b>Сервер не ответил.
              </div>
            ) : (
              <div className="skel"></div>
            )}
          </div>
        </div>
      </div>
    )
  }
  const b = toVariant(apiBase)
  const v = toVariant(apiVar)
  const max = Math.max(b.c ?? 0, v.c ?? 0, 0.1) * 1.12
  const rows: [string, string, string][] = [
    ['Срок доставки', b.d, v.d],
    [
      'Тонн к сроку ' + dm(s.due),
      fmt(Math.round(apiBase.delivered_by_due_t)) + ' т',
      fmt(Math.round(apiVar.delivered_by_due_t)) + ' т',
    ],
    [
      'Доставлено в навигацию',
      fmt(Math.round(b.water)) + ' т',
      fmt(Math.round(v.water)) + ' т',
    ],
    [
      'Недовоз',
      fmt(Math.round(apiBase.undelivered_t)) + ' т',
      fmt(Math.round(apiVar.undelivered_t)) + ' т',
    ],
    ['Стоимость', mln(b.c), mln(v.c)],
    ['Доп. ресурсы', '—', v.res],
    ['Затронуто других поставок', '0', String(apiVar.affected.length)],
    ['Оставшиеся риски', b.lim[0] ?? '—', v.lim[0] ?? '—'],
  ]
  const shipment = s

  return (
    <div className="page">
      {notice}
      <div className="page-h">
        <div>
          <h1>Сценарии</h1>
          <p>
            Модельный расчёт на срез {dm(calc.as_of)}, 06:00 ·{' '}
            {calc.algorithm_version}. Это результат модели, а не исторический
            факт навигации.
          </p>
        </div>
      </div>
      <div className="sc-grid">
        {list}
        <div className="sc-main">
          <div className="sc-hero">
            <div className="sc-col">
              <h3>Исходный план</h3>
              <div className="big bad tnum">{b.d}</div>
              <div className="mm">
                <RouteMap
                  options={{
                    ...MINI,
                    geo: geo ?? undefined,
                    all,
                    sel: shipment.id,
                    list: [shipment],
                  }}
                />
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
                  options={{
                    ...MINI,
                    geo: geo ?? undefined,
                    all,
                    sel: shipment.id,
                    list: [shipment],
                    alt: v.seg,
                  }}
                />
              </div>
            </div>
          </div>
          <div className="barc">
            <h4 style={{ fontSize: 15 }}>Стоимость, млн ₽ · одна шкала</h4>
            <div className="br">
              <span>Исходный план</span>
              <div className="tk">
                <i style={{ width: `${((b.c ?? 0) / max) * 100}%` }}></i>
              </div>
              <b className="tnum">{mln(b.c)}</b>
            </div>
            <div className="br">
              <span>Сценарий</span>
              <div className="tk">
                <i
                  className="s"
                  style={{ width: `${((v.c ?? 0) / max) * 100}%` }}
                ></i>
              </div>
              <b className="tnum">{mln(v.c)}</b>
            </div>
            <p className="note" style={{ marginTop: 12 }}>
              Стоимость исходного плана при срыве не считается: без данных о
              зимнике и авиации она неизвестна, а не равна нулю.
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
              onClick={() => openScenario(calc, v.id)}
            >
              Открыть на карте
            </button>
            {cur.canDelete && (
              <button
                className="btn btn-outline btn-sm"
                onClick={() => removeScenario(cur.id)}
              >
                <Icon name="left" /> Удалить сохранённый сценарий
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
