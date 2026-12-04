import { DEPTH, dateOf } from '@/data/northway'

const W = 380
const H = 170
const L = 34
const R = 6
const T = 10
const B = 22
const x = (d: number) => L + (d / 77) * (W - L - R)
const y = (v: number) => T + (1 - (v - 150) / 230) * (H - T - B)
const pts = (items: { d: number; v: number }[]) =>
  items.map((p) => x(p.d) + ',' + y(p.v)).join(' ')

/** Мини-график глубины в карточке поставки: наблюдения, прогноз, диапазон и день прохода по плану. */
export function MiniChart({ passDay }: { passDay: number }) {
  const forecast = DEPTH.filter((p) => p.d >= 21)
  const band =
    forecast.map((p) => x(p.d) + ',' + y(p.hi)).join(' ') +
    ' ' +
    forecast
      .slice()
      .reverse()
      .map((p) => x(p.d) + ',' + y(p.lo))
      .join(' ')
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Глубина на перекате: прогноз опускается ниже 290 см около 14.08"
    >
      {[200, 250, 300, 350].map((t) => (
        <g key={t}>
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} stroke="#E8EEF3" />
          <text
            x={L - 6}
            y={y(t) + 4}
            fontSize="10"
            fill="#6E7889"
            textAnchor="end"
          >
            {t}
          </text>
        </g>
      ))}
      {[0, 17, 31, 48, 62, 77].map((d) => (
        <text
          key={d}
          x={x(d)}
          y={H - 6}
          fontSize="10"
          fill="#6E7889"
          textAnchor="middle"
        >
          {dateOf(d)}
        </text>
      ))}
      <polygon fill="rgba(0,180,251,.15)" points={band} />
      <line
        x1={L}
        x2={W - R}
        y1={y(290)}
        y2={y(290)}
        stroke="#E0393F"
        strokeDasharray="3 3"
      />
      <line
        x1={L}
        x2={W - R}
        y1={y(220)}
        y2={y(220)}
        stroke="#F5A524"
        strokeDasharray="3 3"
      />
      <polyline
        fill="none"
        stroke="#2B2D30"
        strokeWidth="2.4"
        points={pts(DEPTH.filter((p) => p.d <= 21))}
      />
      <polyline
        fill="none"
        stroke="#00B4FB"
        strokeWidth="2.4"
        strokeDasharray="5 4"
        points={pts(forecast)}
      />
      <line
        x1={x(21)}
        x2={x(21)}
        y1={T}
        y2={H - B}
        stroke="#2B2D30"
        strokeDasharray="2 3"
      />
      <line
        x1={x(passDay)}
        x2={x(passDay)}
        y1={T}
        y2={H - B}
        stroke="#E0393F"
      />
      <text
        x={x(passDay) + 4}
        y={T + 12}
        fontSize="10"
        fontWeight="700"
        fill="#E0393F"
      >
        план
      </text>
    </svg>
  )
}
