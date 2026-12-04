import { Link } from 'react-router-dom'
import { Icon } from '@/components/Icon'
import type { IconName } from '@/components/Icon'
import { useApp } from './appContext'
import type { DemoState, LoadState, View } from './appContext'

const TABS: [View, IconName, string][] = [
  ['map', 'map', 'Оперативная карта'],
  ['table', 'table', 'Поставки'],
  ['scn', 'flask', 'Сценарии'],
]

const PILL: Record<LoadState, [string, string]> = {
  ok: ['', 'Прогноз на 05.08 · 06:00'],
  stale: ['stale', 'Дата изменена — нужен пересчёт'],
  calc: ['run', 'Выполняется расчёт…'],
  loading: ['run', 'Загрузка данных…'],
  srcerr: ['stale', 'Гидроданные недоступны'],
}

const STATES: [DemoState, string][] = [
  ['loading', 'Загрузка данных'],
  ['calc', 'Выполняется расчёт'],
  ['srcerr', 'Источник гидроданных недоступен'],
  ['nodata', 'Поставка без данных (NH-025)'],
  ['noalt', 'Нет выполнимой альтернативы (NH-021)'],
  ['ok', 'Вернуть демо-результат'],
]

interface Props {
  menuOpen: boolean
  onMenu: (open: boolean) => void
}

export function AppTopBar({ menuOpen, onMenu }: Props) {
  const { view, setView, saved, st, demoState } = useApp()
  const [pillClass, pillText] = PILL[st]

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
        <button className="chip opt">
          <Icon name="pin" />
          Бассейн Яны <small>Якутия</small>
        </button>
        <button className="chip opt">
          <Icon name="ship" />
          Навигация 2026
        </button>
        <span className={`statepill ${pillClass}`}>
          <i></i>
          <span>{pillText}</span>
        </span>
        <span className="demo-tag">демо</span>
        <button
          className="ibtn"
          aria-label="Демонстрация состояний"
          aria-expanded={menuOpen}
          onClick={() => onMenu(!menuOpen)}
        >
          <Icon name="layers" />
        </button>
      </div>
      <div className="menu" hidden={!menuOpen}>
        <h5>Показать состояние</h5>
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
