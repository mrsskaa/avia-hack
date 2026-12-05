import { Icon } from '@/components/Icon'
import { dm } from '@/lib/format'
import { dayToIso, useApp } from './appContext'

const MAX_DAY = 77
const x = (d: number) => (d / MAX_DAY) * 600
const dayOf = (iso: string) =>
  Math.round((Date.parse(iso) - Date.parse('2026-07-15')) / 86_400_000)

export function Dock({ onCollapse }: { onCollapse: () => void }) {
  const { day, setDay, st, sel, recalc, corridorForecast, forecast } = useApp()
  const series =
    forecast?.segments.find((s) => s.availability === 'ok') ??
    (corridorForecast?.availability === 'ok' ? corridorForecast : null)
  const threshold = forecast?.threshold_cm ?? 300
  const pts = (series?.points ?? []).filter(
    (p) => p.value !== null && dayOf(p.date) >= 0 && dayOf(p.date) <= MAX_DAY,
  )
  const vals = pts.map((p) => p.value!).concat(threshold)
  const lo = Math.min(...vals) - 10
  const hi = Math.max(...vals) + 10
  const y = (v: number) => 4 + (1 - (v - lo) / (hi - lo)) * 30
  const line = (observed: boolean) =>
    pts
      .filter((p) => p.observed === observed)
      .map((p) => `${x(dayOf(p.date))},${y(p.value!)}`)
      .join(' ')
  return (
    <div className={`fp dock ${sel ? '' : 'wide'}`}>
      <div>
        <div className="lbl">Дата анализа</div>
        <div className="dt tnum">{dm(dayToIso(day))}.2026</div>
        <div className="hint">
          Сдвиньте и пересчитайте, чтобы получить срез на другой день
        </div>
      </div>
      <div className="slider">
        <div className="sl-cap">
          <span>
            <b>Глубина: {series ? series.segment_id : 'нет ряда'}</b>
          </span>
          <span className="k">
            <span>
              <i></i>факт
            </span>
            <span>
              <i className="f"></i>прогноз
            </span>
            <span>
              <i className="t"></i>
              {Math.round(threshold)} см
            </span>
          </span>
        </div>
        <svg viewBox="0 0 600 38" preserveAspectRatio="none" aria-hidden="true">
          {pts.length > 1 && (
            <>
              <line
                x1="0"
                x2="600"
                y1={y(threshold)}
                y2={y(threshold)}
                stroke="#E0393F"
                strokeDasharray="3 3"
              />
              <polyline
                fill="none"
                style={{ stroke: 'var(--ink)' }}
                strokeWidth="2"
                points={line(true)}
              />
              <polyline
                fill="none"
                stroke="#00B4FB"
                strokeWidth="2"
                strokeDasharray="5 4"
                points={line(false)}
              />
            </>
          )}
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
          max={MAX_DAY}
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
      <button
        className="ibtn dock-hide"
        aria-label="Свернуть шкалу дат"
        title="Свернуть"
        onClick={onCollapse}
      >
        <Icon name="minus" />
      </button>
    </div>
  )
}
