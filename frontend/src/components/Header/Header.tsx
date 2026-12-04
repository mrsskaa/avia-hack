import { Link } from 'react-router-dom'
import styles from './Header.module.css'

export function Header() {
  return (
    <header className={styles.header}>
      <nav className="container" aria-label="Главная навигация">
        <Link className={styles.brand} to="/">
          Avia Hack
        </Link>
      </nav>
    </header>
  )
}
