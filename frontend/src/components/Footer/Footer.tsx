import { Link } from 'react-router-dom'
import { Logo } from '@/components/Logo/Logo'
import styles from './Footer.module.css'

export function Footer() {
  return (
    <footer className={styles.footer}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.brand}>
          <Logo height={22} />
          <p>
            Northay помогает заранее увидеть угрозу срыва северного завоза и
            сравнить варианты доставки.
          </p>
        </div>
        <nav aria-label="Навигация в футере" className={styles.nav}>
          <a href="#about">О продукте</a>
          <a href="#how">Как работает</a>
          <a href="#features">Возможности</a>
          <Link to="/app">Открыть демо</Link>
        </nav>
        <p className={styles.note}>
          Демонстрационный проект кейс-чемпионата МАИ, кейс «Северный завоз».
          Работает на открытых и синтетических данных. Не является частью ФГИС
          «Северный завоз».
        </p>
      </div>
    </footer>
  )
}
