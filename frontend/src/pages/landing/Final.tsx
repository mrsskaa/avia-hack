import { Icon } from '@/components/Icon'

export function Final() {
  return (
    <section className="sec" style={{ paddingTop: '0' }}>
      <div className="wrap">
        <div className="final" data-rv>
          <svg
            className="final-art"
            viewBox="0 0 800 560"
            preserveAspectRatio="xMaxYMid slice"
            aria-hidden="true"
          >
            <path
              d="M820 40 C 640 120, 640 260, 520 320 S 300 420, 260 600"
              fill="none"
              stroke="rgba(255,255,255,.55)"
              strokeWidth="2.5"
            />
            <path
              d="M820 220 C 700 260, 660 360, 560 400 S 420 520, 400 600"
              fill="none"
              stroke="rgba(255,255,255,.28)"
              strokeWidth="1.5"
              strokeDasharray="3 9"
            />
            <circle cx="520" cy="320" r="9" fill="#fff" />
            <circle cx="560" cy="400" r="6" fill="rgba(255,255,255,.7)" />
            <circle cx="660" cy="150" r="6" fill="#fff" />
          </svg>
          <div className="final-in">
            <h2>Чтобы груз дошёл до&nbsp;каждого посёлка</h2>
            <p>
              Посмотрите, какие решения доступны, когда меняются условия
              доставки.
            </p>
            <a className="btn" href="/app" data-open-app>
              Открыть Northway{' '}
              <span className="arr" style={{ background: 'var(--sky)' }}>
                <Icon name="arrow" />
              </span>
            </a>
          </div>
        </div>
      </div>
    </section>
  )
}
