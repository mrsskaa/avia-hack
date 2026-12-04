import { Link } from 'react-router-dom'
import { Icon, type IconName } from '@/components/Icon/Icon'
import { Logo } from '@/components/Logo/Logo'
import { DEMO } from '@/data/demo'
import type { AppView } from './filters'
import styles from './App.module.css'

const TABS: { id: AppView; label: string; icon: IconName }[] = [
  { id: 'map', label: 'Оперативная карта', icon: 'map' },
  { id: 'table', label: 'Поставки', icon: 'table' },
  { id: 'scenarios', label: 'Сценарии', icon: 'scenario' },
]

const DATES = [
  { value: '2026-07-22', label: '22.07.2026' },
  { value: '2026-08-05', label: '05.08.2026' },
  { value: '2026-08-19', label: '19.08.2026' },
]

interface AppTopBarProps {
  view: AppView
  onView: (v: AppView) => void
  analysisDate: string
  onDate: (d: string) => void
  savedCount: number
}

export function AppTopBar({
  view,
  onView,
  analysisDate,
  onDate,
  savedCount,
}: AppTopBarProps) {
  return (
    <header className={styles.topbar}>
      <Link
        to="/"
        viewTransition
        className={styles.topLogo}
        aria-label="Northay — на лендинг"
      >
        <Logo height={22} />
      </Link>

      <nav className={styles.tabs} aria-label="Разделы приложения">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            className={`${styles.tab} ${view === t.id ? styles.tabActive : ''}`}
            aria-current={view === t.id ? 'page' : undefined}
            onClick={() => onView(t.id)}
          >
            <Icon name={t.icon} size={18} />
            <span>{t.label}</span>
            {t.id === 'scenarios' && savedCount > 0 && (
              <span className={styles.tabCount}>{savedCount}</span>
            )}
          </button>
        ))}
      </nav>

      <div className={styles.context}>
        <label className={styles.ctxField}>
          <span>Территория</span>
          <select defaultValue="yana" aria-describedby="demo-note">
            <option value="yana">{DEMO.territory}</option>
          </select>
        </label>
        <label className={styles.ctxField}>
          <span>Сезон</span>
          <select defaultValue="nav2026">
            <option value="nav2026">{DEMO.season}</option>
          </select>
        </label>
        <label className={styles.ctxField}>
          <span>Дата анализа</span>
          <select value={analysisDate} onChange={(e) => onDate(e.target.value)}>
            {DATES.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>
        </label>
        <span id="demo-note" className="demo-tag">
          Демо · синтетика
        </span>
      </div>
    </header>
  )
}
