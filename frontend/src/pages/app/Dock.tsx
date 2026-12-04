import { DEPTH, dateOf } from '@/data/northway'
import { useApp } from './appContext'

const x = (d: number) => (d / 77) * 600
const y = (v: number) => 4 + (1 - (v - 150) / 230) * 30
const pts = (items: { d: number; v: number }[]) =>
  items.map((p) => x(p.d) + ',' + y(p.v)).join(' ')

export function Dock() {
  const { day, setDay, st, sel, recalc } = useApp()
  return (
    <div className={`fp dock ${sel ? '' : 'wide'}`}>
      <div>
        <div className="lbl">Дата анализа</div>
        <div className="dt tnum">{dateOf(day)}.2026</div>
        <div className="hint">
          Сдвиньте, чтобы посмотреть прогноз на другой день
        </div>
      </div>
      <div className="slider">
        <div className="sl-cap">
          <span>
            <b>Глубина на перекате Яны</b>
          </span>
          <span className="k">
            <span>
              <i></i>факт
            </span>
            <span>
              <i className="f"></i>прогноз
            </span>
            <span>
              <i className="t"></i>290 см
            </span>
          </span>
        </div>
        <svg viewBox="0 0 600 38" preserveAspectRatio="none" aria-hidden="true">
          <line
            x1="0"
            x2="600"
            y1={y(290)}
            y2={y(290)}
            stroke="#E0393F"
            strokeDasharray="3 3"
          />
          <polyline
            fill="none"
            stroke="#2B2D30"
            strokeWidth="2"
            points={pts(DEPTH.filter((p) => p.d <= 21))}
          />
          <polyline
            fill="none"
            stroke="#00B4FB"
            strokeWidth="2"
            strokeDasharray="5 4"
            points={pts(DEPTH.filter((p) => p.d >= 21))}
          />
          <line
            x1={x(day)}
            x2={x(day)}
            y1="0"
            y2="38"
            stroke="#00B4FB"
            strokeWidth="2"
          />
        </svg>
        <input
          type="range"
          min={0}
          max={77}
          value={day}
          aria-label="Дата анализа в навигации"
          onChange={(e) => setDay(Number(e.target.value))}
        />
        <div className="ticks">
          <span>15.07</span>
          <span>01.08</span>
          <span>15.08</span>
          <span>01.09</span>
          <span>15.09</span>
          <span>30.09</span>
        </div>
      </div>
      <button
        className="btn btn-primary btn-sm"
        hidden={st !== 'stale'}
        onClick={recalc}
      >
        Пересчитать
      </button>
    </div>
  )
}
