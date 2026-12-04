import { Icon } from '@/components/Icon'
import { AppMini } from './AppMini'

export function Preview() {
  return (
    <section className="sec pv-sec" id="preview" aria-labelledby="pvTitle">
      <div
        className="glow"
        style={{
          width: '520px',
          height: '520px',
          left: '-200px',
          top: '40px',
          background: '#1EAFF7',
          opacity: '.25',
        }}
      ></div>
      <div className="wrap" style={{ position: 'relative' }}>
        <div className="pv-head">
          <div>
            <span className="eyebrow">Рабочее место</span>
            <h2 className="sec-title" id="pvTitle" data-rv>
              Вся навигация — на&nbsp;одной карте
            </h2>
          </div>
          <div>
            <p className="sec-lead" data-rv>
              Поставки слева, карта в центре, разбор и варианты справа, сезон —
              на шкале внизу.
            </p>
          </div>
        </div>
        <div className="pv-stage" id="pvStage">
          <div className="pv-glow"></div>
          <a
            className="pv-frame"
            id="pvFrame"
            href="/app"
            data-open-app
            aria-label="Открыть Northway"
          >
            <div className="app-mini">
              <AppMini />
            </div>
          </a>
          <a className="btn btn-primary pv-cta" href="/app" data-open-app>
            Открыть Northway{' '}
            <span className="arr">
              <Icon name="arrow" />
            </span>
          </a>
        </div>
      </div>
    </section>
  )
}
