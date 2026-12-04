import { DEPTH, dateOf } from '@/data/northway'

const W = 760
const H = 330
const L = 48
const R = 12
const T = 20
const B = 36
const Y0 = 150
const Y1 = 380

const x = (d: number) => L + (d / 77) * (W - L - R)
const y = (v: number) => T + (1 - (v - Y0) / (Y1 - Y0)) * (H - T - B)
const pts = (items: { d: number; v: number }[]) =>
  items.map((p) => x(p.d) + ',' + y(p.v)).join(' ')

interface MarkProps {
  cls: string
  d: number
  v: number
  color: string
  text: string
  row: number
  left?: boolean
}

function Mark({ cls, d, v, color, text, row, left }: MarkProps) {
  const w = text.length * 7.2 + 20
  const rx = left ? x(d) - w - 8 : x(d) + 8
  const ry = T + 4 + row * 36
  return (
    <g className={`ch-mark ${cls}`}>
      <line
        x1={x(d)}
        x2={x(d)}
        y1={T}
        y2={H - B}
        stroke={color}
        strokeWidth="1.5"
        strokeDasharray="3 3"
      />
      <circle
        cx={x(d)}
        cy={y(v)}
        r="7"
        fill="#fff"
        stroke={color}
        strokeWidth="3"
      />
      <rect x={rx} y={ry} width={w} height="28" rx="8" fill={color} />
      <text className="ch-pin" x={rx + 10} y={ry + 19} fill="#fff">
        {text}
      </text>
    </g>
  )
}

/** Глубина на перекате за сезон: наблюдения, прогноз, диапазон и пороги осадки. */
export function SeasonChart() {
  const forecast = DEPTH.filter((p) => p.d >= 21)
  const observed = DEPTH.filter((p) => p.d <= 21)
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
      id="seasonChart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Глубина падает. 5 августа Northway видит, что около 14 августа она опустится ниже осадки танкера в грузу. По плану танкер подходит к перекату 22 августа."
    >
      {[150, 200, 250, 300, 350].map((t) => (
        <g key={t}>
          <line className="ch-grid" x1={L} x2={W - R} y1={y(t)} y2={y(t)} />
          <text className="ch-tick" x={L - 8} y={y(t) + 4} textAnchor="end">
            {t}
          </text>
        </g>
      ))}
      {[0, 17, 31, 48, 62, 77].map((d) => (
        <text
          key={d}
          className="ch-tick"
          x={x(d)}
          y={H - 10}
          textAnchor="middle"
        >
          {dateOf(d)}
        </text>
      ))}
      <polygon className="ch-band" points={band} />
      <line className="ch-thr" x1={L} x2={W - R} y1={y(290)} y2={y(290)} />
      <text className="ch-thrl" x={L + 8} y={y(290) + 18} fill="#E0393F">
        290 см · танкер в грузу
      </text>
      <line className="ch-thr2" x1={L} x2={W - R} y1={y(220)} y2={y(220)} />
      <text className="ch-thrl" x={L + 8} y={y(220) + 18} fill="#C27A00">
        220 см · с недогрузом
      </text>
      <polyline className="ch-obs" pathLength="1" points={pts(observed)} />
      <polyline
        className="ch-fc"
        pathLength="1"
        strokeDasharray="1"
        points={pts(forecast)}
      />
      <Mark
        cls="m1"
        d={21}
        v={DEPTH[21].v}
        color="#00B4FB"
        text="05.08 · сигнал Northway"
        row={0}
        left
      />
      <Mark
        cls="m2"
        d={30}
        v={290}
        color="#C27A00"
        text="≈14.08 · окно закрыто"
        row={1}
      />
      <Mark
        cls="m3"
        d={38}
        v={DEPTH[38].v}
        color="#E0393F"
        text="22.08 · по плану у переката"
        row={2}
      />
    </svg>
  )
}
