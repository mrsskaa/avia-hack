import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Icon } from '@/components/Icon/Icon'
import { Logo } from '@/components/Logo/Logo'
import styles from './Header.module.css'

const NAV = [
  { href: '#about', label: 'О продукте' },
  { href: '#how', label: 'Как работает' },
  { href: '#features', label: 'Возможности' },
  { href: '#demo', label: 'Демо' },
]

export function Header() {
  const [scrolled, setScrolled] = useState(() => window.scrollY > 8)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  return (
    <header className={`${styles.header} ${scrolled ? styles.scrolled : ''}`}>
      <div className={`container ${styles.inner}`}>
        <Link to="/" className={styles.brand} aria-label="Northay — на главную">
          <Logo height={24} />
        </Link>

        <nav aria-label="Разделы лендинга" className={styles.nav}>
          {NAV.map((item) => (
            <a key={item.href} href={item.href} className={styles.navLink}>
              {item.label}
            </a>
          ))}
        </nav>

        <div className={styles.actions}>
          <Link to="/app" viewTransition className="btn btn-primary btn-sm">
            Открыть Northay
          </Link>
          <button
            type="button"
            className={styles.menuBtn}
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label={open ? 'Закрыть меню' : 'Открыть меню'}
            onClick={() => setOpen((v) => !v)}
          >
            <Icon name={open ? 'close' : 'menu'} size={22} />
          </button>
        </div>
      </div>

      {open && (
        <nav
          id="mobile-nav"
          aria-label="Разделы лендинга"
          className={styles.mobileNav}
        >
          {NAV.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className={styles.mobileLink}
              onClick={() => setOpen(false)}
            >
              {item.label}
            </a>
          ))}
          <Link to="/app" viewTransition className="btn btn-primary">
            Открыть Northay
          </Link>
        </nav>
      )}
    </header>
  )
}
