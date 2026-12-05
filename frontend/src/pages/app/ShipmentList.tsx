import { Fragment } from 'react'
import { Icon } from '@/components/Icon'
import { GICON, ORDER, ST } from '@/data/northway'
import type { Shipment, Status } from '@/data/northway'
import { fmt } from '@/lib/format'
import { isAttention, useApp } from './appContext'
import type { StatusFilter } from './appContext'

const SEGMENTS: [StatusFilter, string][] = [
  ['all', 'Все'],
  ['att', 'Внимание'],
  ['nd', 'Нет данных'],
]
const GROUPS: [string, Status[]][] = [
  ['Требуют решения', ['delayed', 'risk']],
  ['Нужны данные', ['no_data']],
  ['В графике', ['on_track', 'delivered']],
]

const count = (all: Shipment[], f: StatusFilter) =>
  all.filter(
    (s) => f === 'all' || (f === 'att' ? isAttention(s) : s.st === 'no_data'),
  ).length

interface Props {
  chipsOpen: boolean
  onChips: (open: boolean) => void
  onCollapse: () => void
}

export function ShipmentList({ chipsOpen, onChips, onCollapse }: Props) {
  const {
    filter,
    setFilter,
    extra,
    toggleExtra,
    q,
    setQ,
    visible,
    sel,
    select,
    st,
    resetFilters,
    all,
    error,
    retry,
  } = useApp()
  const sorted: Shipment[] = [...visible].sort(
    (a, b) => ORDER[a.st] - ORDER[b.st],
  )

  let content
  if (st === 'srcerr' && !all.length) {
    content = (
      <div className="empty bad" style={{ margin: '10px 6px' }}>
        <b>Сервер Northway недоступен</b>
        Причина: {error}. Данные не показываются, пока API не ответит.
        <br />
        <button
          className="btn btn-outline btn-sm"
          style={{ marginTop: 12 }}
          onClick={retry}
        >
          Повторить
        </button>
      </div>
    )
  } else if (st === 'loading') {
    content = [0, 1, 2, 3, 4].map((i) => <div key={i} className="skel"></div>)
  } else if (!sorted.length) {
    content = (
      <div className="empty" style={{ margin: '10px 6px' }}>
        <b>Ничего не найдено</b>Измените фильтр или поиск.
        <br />
        <button
          className="btn btn-outline btn-sm"
          style={{ marginTop: 12 }}
          onClick={resetFilters}
        >
          Показать все
        </button>
      </div>
    )
  } else {
    content = GROUPS.map(([title, statuses]) => {
      const items = sorted.filter((s) => statuses.includes(s.st))
      if (!items.length) return null
      return (
        <Fragment key={title}>
          <p className="sgrp">
            {title} · {items.length}
          </p>
          {items.map((s) => (
            <button
              key={s.id}
              className="si2r"
              aria-current={sel === s.id}
              onClick={() => select(s.id)}
            >
              <span className="gi">
                <Icon name={GICON[s.g] ?? 'box'} />
              </span>
              <span>
                <span className="t1">
                  <span className="id">{s.id}</span>
                  <span className={`stx ${ST[s.st][1]}`}>
                    <i></i>
                    {ST[s.st][0]}
                  </span>
                </span>
                <span className="nm">{s.cargo}</span>
                <span className="mt tnum">
                  {fmt(s.v)} т → {s.toName} · план {s.plan}
                </span>
                {s.win && (
                  <span className="win">
                    <Icon name="clock" />
                    {s.win}
                  </span>
                )}
                {s.st === 'delayed' && (
                  <span className="win bad">
                    <Icon name="clock" />
                    прогноз {s.fc}
                  </span>
                )}
              </span>
            </button>
          ))}
        </Fragment>
      )
    })
  }

  return (
    <aside className="fp p-left" aria-label="Поставки">
      <div className="lp-h">
        <h2>
          Поставки{' '}
          <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span className="note tnum">
              {sorted.length} из {all.length}
            </span>
            <button
              className={`ibtn fbtn ${extra ? 'on' : ''}`}
              aria-expanded={chipsOpen}
              aria-label="Ещё фильтры"
              onClick={() => onChips(!chipsOpen)}
            >
              <Icon name="filter" />
            </button>
            <button
              className="ibtn"
              aria-label="Свернуть список поставок"
              title="Свернуть"
              onClick={onCollapse}
            >
              <Icon name="left" />
            </button>
          </span>
        </h2>
        <label className="search">
          <Icon name="search" />
          <span className="vh">Поиск</span>
          <input
            placeholder="Поставка, груз или пункт"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>
        <div className="segf-row">
          <div className="segf" role="group" aria-label="Статус">
            {SEGMENTS.map(([key, label]) => (
              <button
                key={key}
                aria-pressed={filter === key}
                onClick={() => setFilter(key)}
              >
                {label}
                <span>{count(all, key)}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="fchips" hidden={!chipsOpen}>
          {(
            [
              ['fuel', 'Топливо и уголь'],
              ['cat1', '1-я категория'],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              className="fc"
              aria-pressed={extra === key}
              onClick={() => toggleExtra(key)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      <div className="slist">{content}</div>
    </aside>
  )
}
