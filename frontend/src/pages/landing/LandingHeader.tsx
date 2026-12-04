import { Icon } from '@/components/Icon'
import { Wordmark } from '@/components/Wordmark'

export function LandingHeader() {
  return (
    <header className="lp-header on-dark" id="lpHeader">
      <Wordmark />
      <nav className="lp-nav" aria-label="Основная навигация">
        <a className="nl" href="#problem">
          Проблема
        </a>
        <a className="nl" href="#how">
          Как работает
        </a>
        <a className="nl" href="#features">
          Возможности
        </a>
        <a className="nl" href="#demo">
          Демо
        </a>
        <a className="btn btn-primary btn-sm" href="/app" data-open-app>
          Открыть Northway{' '}
          <span className="arr">
            <Icon name="arrow" />
          </span>
        </a>
      </nav>
    </header>
  )
}
