import { Link } from 'react-router-dom'
import { Icon } from '@/components/Icon'
import type { IconName } from '@/components/Icon'
import { useApp } from './appContext'
import type { DemoState, LoadState, View } from './appContext'
import { dm } from '@/lib/format'
import { useTheme } from '@/lib/theme'

const TABS: [View, IconName, string][] = [
  ['map', 'map', 'Оперативная карта'],
  ['table', 'table', 'Поставки'],
  ['scn', 'flask', 'Сценарии'],
]

const pill = (st: LoadState, asOf: string): [string, string] =>
  ({
    ok: ['', `Срез на ${dm(asOf)} · 06:00`],
    stale: ['stale', 'Дата изменена — нужен пересчёт'],
    calc: ['run', 'Выполняется расчёт…'],
    loading: ['run', 'Загрузка данных…'],
    srcerr: ['stale', 'Сервер недоступен'],
  })[st] as [string, string]

const STATES: [DemoState, string][] = [
  ['nodata', 'Поставка без данных (NH-025)'],
  ['noalt', 'Нет выполнимой альтернативы (NH-021)'],
]

interface Props {
  menuOpen: boolean
  onMenu: (open: boolean) => void
}

export function AppTopBar({ menuOpen, onMenu }: Props) {
  const { view, setView, saved, st, demoState, asOf } = useApp()
  const [pillClass, pillText] = pill(st, asOf)
  const { theme, toggle } = useTheme()
  const dark = theme === 'dark'

  return (
    <header className="top">
      <Link className="back" to="/" aria-label="На лендинг">
        <Icon name="left" />
      </Link>
      <Link className="wm" to="/" aria-label="Northway — на лендинг">
        <span className="n">North</span>
        <span className="w">way</span>
      </Link>
      <div className="tabs" role="tablist" aria-label="Разделы">
        {TABS.map(([key, icon, label]) => (
          <button
            key={key}
            role="tab"
            aria-selected={view === key}
            onClick={() => setView(key)}
          >
            <Icon name={icon} />
            <span className="tl2">{label}</span>
            {key === 'scn' && (
              <span className="cnt" hidden={!saved.length}>
                {saved.length}
              </span>
            )}
          </button>
        ))}
      </div>
      <div className="ctx-chips">
        {st !== 'ok' && (
          <span className={`statepill ${pillClass}`}>
            <i></i>
            <span>{pillText}</span>
          </span>
        )}
        <button
          className="ibtn"
          aria-label="Показательные поставки"
          aria-expanded={menuOpen}
          onClick={() => onMenu(!menuOpen)}
        >
          <Icon name="layers" />
        </button>
        <button
          className={`ibtn theme-tg ${dark ? 'is-dark' : ''}`}
          aria-label={dark ? 'Светлая тема' : 'Тёмная тема'}
          title={dark ? 'Светлая тема' : 'Тёмная тема'}
          onClick={(e) => {
            const r = e.currentTarget.getBoundingClientRect()
            toggle({ x: r.left + r.width / 2, y: r.top + r.height / 2 })
          }}
        >
          <span className="tg-sun">
            <Icon name="sun" />
          </span>
          <span className="tg-moon">
            <Icon name="moon" />
          </span>
        </button>
      </div>
      <div className="menu" hidden={!menuOpen}>
        <h5>Показательные поставки</h5>
        {STATES.map(([key, label]) => (
          <button
            key={key}
            onClick={() => {
              onMenu(false)
              demoState(key)
            }}
          >
            {label}
          </button>
        ))}
      </div>
    </header>
  )
}
