import { Link } from 'react-router-dom'
import { Icon } from '@/components/Icon'
import { Wordmark } from '@/components/Wordmark'

export function NotFoundPage() {
  return (
    <main
      style={{
        display: 'grid',
        placeItems: 'center',
        minHeight: '100vh',
        padding: 24,
      }}
    >
      <div style={{ maxWidth: 520, textAlign: 'center' }}>
        <Wordmark href="/" />
        <div
          className="overlay-c"
          style={{
            position: 'static',
            transform: 'none',
            width: 'auto',
            padding: 0,
            marginTop: 32,
          }}
        >
          <div className="si2" style={{ margin: '0 auto' }}>
            <Icon name="map" />
          </div>
          <h3>Такой страницы нет</h3>
          <p>
            Возможно, ссылка устарела. Вернитесь на главную или откройте рабочее
            место.
          </p>
          <div
            style={{
              display: 'flex',
              gap: 10,
              justifyContent: 'center',
              marginTop: 20,
              flexWrap: 'wrap',
            }}
          >
            <Link className="btn btn-primary btn-sm" to="/">
              На главную
            </Link>
            <Link className="btn btn-outline btn-sm" to="/app">
              Открыть Northway
            </Link>
          </div>
        </div>
      </div>
    </main>
  )
}
