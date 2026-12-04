import { Link } from 'react-router-dom'
import { Icon } from '@/components/Icon/Icon'
import { Logo } from '@/components/Logo/Logo'
import styles from './NotFoundPage.module.css'

export function NotFoundPage() {
  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <Link to="/" aria-label="Northay — на главную">
          <Logo height={24} />
        </Link>
      </header>
      <main className={styles.card}>
        <p className={styles.code}>
          <Icon name="ship" size={56} className={styles.icon} />
          404
        </p>
        <h1 className={styles.title}>Ой… Мы не можем найти эту страницу</h1>
        <p className={styles.text}>
          Похоже, маршрут сюда не проложен. Вернитесь на главную или откройте
          рабочую карту.
        </p>
        <div className={styles.actions}>
          <Link to="/" className="btn btn-primary btn-lg">
            На главную
          </Link>
          <Link to="/app" className="btn btn-secondary btn-lg">
            Открыть Northay
          </Link>
        </div>
      </main>
    </div>
  )
}
