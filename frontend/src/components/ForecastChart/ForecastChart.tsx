import { DEMO, FORECAST, THRESHOLDS } from '@/data/demo'
import { formatDate } from '@/utils/northay'
import styles from './ForecastChart.module.css'

interface ForecastChartProps {
  /** Дата планового прохода проблемного участка, ISO */
  plannedPass?: string
  compact?: boolean
}

const W = 640
const H = 280
const PAD = { l: 48, r: 16, t: 18, b: 34 }
const Y_MIN = 150
const Y_MAX = 380

export function ForecastChart({
  plannedPass,
  compact = false,
}: ForecastChartProps) {
  const n = FORECAST.length
  const x = (i: number) => PAD.l + (i / (n - 1)) * (W - PAD.l - PAD.r)
  const y = (v: number) =>
    PAD.t + (1 - (v - Y_MIN) / (Y_MAX - Y_MIN)) * (H - PAD.t - PAD.b)

  const observed = FORECAST.map((p, i) =>
    p.observed === null ? null : `${x(i)},${y(p.observed)}`,
  ).filter(Boolean)
  const forecast = FORECAST.map((p, i) =>
    p.forecast === null ? null : `${x(i)},${y(p.forecast)}`,
  ).filter(Boolean)
  const upper = FORECAST.map((p, i) =>
    p.high === null ? null : `${x(i)},${y(p.high)}`,
  ).filter(Boolean)
  const lower = FORECAST.map((p, i) =>
    p.low === null ? null : `${x(i)},${y(p.low)}`,
  )
    .filter(Boolean)
    .reverse()

  const analysisIdx = FORECAST.findIndex((p) => p.date === DEMO.analysisDate)
  const passIdx = plannedPass
    ? FORECAST.findIndex((p) => p.date === plannedPass)
    : -1
  const crossIdx = FORECAST.findIndex(
    (p) => p.forecast !== null && p.forecast < 290,
  )

  const yTicks = [150, 200, 250, 300, 350]
  const xTicks = FORECAST.map((p, i) => ({ p, i })).filter(
    ({ p }) => p.date.endsWith('-01') || p.date.endsWith('-15'),
  )

  const weekly = FORECAST.filter((_, i) => i % 7 === 0)

  return (
    <figure className={`${styles.figure} ${compact ? styles.compact : ''}`}>
      <figcaption className={styles.caption}>
        <span className={styles.captionTitle}>
          Доступная глубина судового хода на перекате, см
        </span>
        <span className={styles.captionMeta}>
          Участок Нижнеянск — Усть-Куйга · синтетический ряд · обновлено{' '}
          {DEMO.hydroUpdated}
        </span>
      </figcaption>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className={styles.svg}
        role="img"
        aria-label={`График глубины на перекате: наблюдения до ${formatDate(DEMO.analysisDate)}, далее прогноз с диапазоном. Прогноз опускается ниже 290 см около ${formatDate(FORECAST[crossIdx]?.date)}.`}
      >
        {yTicks.map((t) => (
          <g key={t}>
            <line
              x1={PAD.l}
              x2={W - PAD.r}
              y1={y(t)}
              y2={y(t)}
              className={styles.grid}
            />
            <text
              x={PAD.l - 8}
              y={y(t) + 4}
              textAnchor="end"
              className={styles.tick}
            >
              {t}
            </text>
          </g>
        ))}
        {xTicks.map(({ p, i }) => (
          <text
            key={p.date}
            x={x(i)}
            y={H - 12}
            textAnchor="middle"
            className={styles.tick}
          >
            {formatDate(p.date)}
          </text>
        ))}

        {/* Зона прогноза */}
        <rect
          x={x(analysisIdx)}
          y={PAD.t}
          width={W - PAD.r - x(analysisIdx)}
          height={H - PAD.t - PAD.b}
          className={styles.forecastZone}
        />

        <polygon
          points={[...upper, ...lower].join(' ')}
          className={styles.band}
        />

        {THRESHOLDS.map((t, k) => (
          <g key={t.value}>
            <line
              x1={PAD.l}
              x2={W - PAD.r}
              y1={y(t.value)}
              y2={y(t.value)}
              className={k === 0 ? styles.thrLoaded : styles.thrLight}
            />
            <text
              x={W - PAD.r - 4}
              y={y(t.value) - 6}
              textAnchor="end"
              className={k === 0 ? styles.thrLabelLoaded : styles.thrLabelLight}
            >
              {t.label}
            </text>
          </g>
        ))}

        <polyline points={observed.join(' ')} className={styles.observed} />
        <polyline points={forecast.join(' ')} className={styles.forecast} />

        <line
          x1={x(analysisIdx)}
          x2={x(analysisIdx)}
          y1={PAD.t}
          y2={H - PAD.b}
          className={styles.now}
        />
        <text
          x={x(analysisIdx) - 6}
          y={PAD.t + 12}
          textAnchor="end"
          className={styles.nowLabel}
        >
          Наблюдения
        </text>
        <text x={x(analysisIdx) + 6} y={PAD.t + 12} className={styles.nowLabel}>
          Прогноз
        </text>

        {crossIdx > 0 && (
          <g transform={`translate(${x(crossIdx)} ${y(290)})`}>
            <circle r="5" className={styles.crossDot} />
          </g>
        )}

        {passIdx > 0 && (
          <g>
            <line
              x1={x(passIdx)}
              x2={x(passIdx)}
              y1={PAD.t + 20}
              y2={H - PAD.b}
              className={styles.pass}
            />
            <text
              x={x(passIdx) + 5}
              y={PAD.t + 34}
              className={styles.passLabel}
            >
              Плановый проход {formatDate(plannedPass)}
            </text>
          </g>
        )}
      </svg>
      <ul className={styles.keys}>
        <li>
          <span className={styles.kObserved} /> Наблюдения
        </li>
        <li>
          <span className={styles.kForecast} /> Прогноз
        </li>
        <li>
          <span className={styles.kBand} /> Диапазон неопределённости
        </li>
      </ul>
      {!compact && (
        <details className={styles.details}>
          <summary>Показать данные таблицей</summary>
          <table>
            <thead>
              <tr>
                <th scope="col">Дата</th>
                <th scope="col">Наблюдение, см</th>
                <th scope="col">Прогноз, см</th>
                <th scope="col">Диапазон, см</th>
              </tr>
            </thead>
            <tbody>
              {weekly.map((p) => (
                <tr key={p.date}>
                  <td>{formatDate(p.date)}</td>
                  <td>{p.observed ?? '—'}</td>
                  <td>{p.forecast ?? '—'}</td>
                  <td>
                    {p.low !== null && p.high !== null
                      ? `${p.low}–${p.high}`
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </figure>
  )
}
