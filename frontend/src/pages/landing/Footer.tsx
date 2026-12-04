import { Wordmark } from '@/components/Wordmark'

export function Footer() {
  return (
    <footer className="lp-footer">
      <div className="wrap">
        <Wordmark style={{ fontSize: 22 }} />
        <nav aria-label="Нижняя навигация">
          <a href="#problem">Проблема</a>
          <a href="#how">Как работает</a>
          <a href="#features">Возможности</a>
          <a href="/app">Открыть демо</a>
        </nav>
        <span>
          Дизайн-прототип · кейс «Северный завоз» · МАИ, 2026. Данные
          демонстрационные, не часть ФГИС.
        </span>
      </div>
    </footer>
  )
}
