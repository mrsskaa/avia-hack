import type { ApiForecastPoint } from '@/api/types'
import { dm } from '@/lib/format'

const W = 380
const H = 170
const L = 34
const R = 6
const T = 10
const B = 22

const dayNo = (iso: string) => Math.round(Date.parse(iso) / 86_400_000)

interface Props {
  points: ApiForecastPoint[]
  threshold: number | null
  passDate: string | null
  windowCloses: string | null
}

/** Мини-график глубины в карточке поставки: измерения, прогноз с диапазоном, порог осадки и день прохода по плану. */
export function MiniChart({
  points,
  threshold,
  passDate,
  windowCloses,
}: Props) {
  const pts = points.filter((p) => p.value !== null)
  if (pts.length < 2) return null
  const d0 = dayNo(pts[0].date)
  const d1 = dayNo(pts[pts.length - 1].date)
  const vals = pts.flatMap((p) => [
    p.value!,
    p.lower ?? p.value!,
    p.upper ?? p.value!,
  ])
  if (threshold !== null) vals.push(threshold)
  const lo = Math.floor((Math.min(...vals) - 10) / 50) * 50
  const hi = Math.ceil((Math.max(...vals) + 10) / 50) * 50
  const x = (iso: string) =>
    L + ((dayNo(iso) - d0) / Math.max(1, d1 - d0)) * (W - L - R)
  const y = (v: number) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B)
  const obs = pts.filter((p) => p.observed)
  const fc = pts.filter((p) => !p.observed)
  const line = (items: ApiForecastPoint[]) =>
    items.map((p) => `${x(p.date)},${y(p.value!)}`).join(' ')
  const band =
    fc.map((p) => `${x(p.date)},${y(p.upper ?? p.value!)}`).join(' ') +
    ' ' +
    fc
      .slice()
      .reverse()
      .map((p) => `${x(p.date)},${y(p.lower ?? p.value!)}`)
      .join(' ')
  const ticks: number[] = []
  for (let t = lo; t <= hi; t += 50) ticks.push(t)
  const labels = [0, 0.25, 0.5, 0.75, 1].map(
    (f) => pts[Math.round(f * (pts.length - 1))].date,
  )
  const issue = obs.length ? obs[obs.length - 1].date : null
  const inRange = (iso: string | null) =>
    iso !== null && dayNo(iso) >= d0 && dayNo(iso) <= d1
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={
        windowCloses
          ? `Глубина на участке: прогноз опускается ниже порога после ${dm(windowCloses)}`
          : 'Глубина на участке: измерения и прогноз'
      }
    >
      {ticks.map((t) => (
        <g key={t}>
          <line
            x1={L}
            x2={W - R}
            y1={y(t)}
            y2={y(t)}
            style={{ stroke: 'var(--line)' }}
          />
          <text
            x={L - 6}
            y={y(t) + 4}
            fontSize="10"
            style={{ fill: 'var(--muted)' }}
            textAnchor="end"
          >
            {t}
          </text>
        </g>
      ))}
      {labels.map((d) => (
        <text
          key={d}
          x={x(d)}
          y={H - 6}
          fontSize="10"
          style={{ fill: 'var(--muted)' }}
          textAnchor="middle"
        >
          {dm(d)}
        </text>
      ))}
      {fc.length > 1 && <polygon fill="rgba(0,180,251,.15)" points={band} />}
      {threshold !== null && (
        <line
          x1={L}
          x2={W - R}
          y1={y(threshold)}
          y2={y(threshold)}
          stroke="#E0393F"
          strokeDasharray="3 3"
        />
      )}
      <polyline
        fill="none"
        style={{ stroke: 'var(--ink)' }}
        strokeWidth="2.4"
        points={line(obs)}
      />
      <polyline
        fill="none"
        stroke="#00B4FB"
        strokeWidth="2.4"
        strokeDasharray="5 4"
        points={line(fc)}
      />
      {issue && (
        <line
          x1={x(issue)}
          x2={x(issue)}
          y1={T}
          y2={H - B}
          style={{ stroke: 'var(--ink)' }}
          strokeDasharray="2 3"
        />
      )}
      {inRange(passDate) && (
        <>
          <line
            x1={x(passDate!)}
            x2={x(passDate!)}
            y1={T}
            y2={H - B}
            stroke="#E0393F"
          />
          <text
            x={x(passDate!) + 4}
            y={T + 12}
            fontSize="10"
            fontWeight="700"
            fill="#E0393F"
          >
            план
          </text>
        </>
      )}
    </svg>
  )
}
