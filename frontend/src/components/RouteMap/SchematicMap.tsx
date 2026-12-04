import { NODES, SEGMENTS, SHOAL } from '@/data/demo'
import type { Shipment } from '@/types/northay'
import { STATUS_META, nodeById, segmentById } from '@/utils/northay'
import { DEFAULT_LAYERS, type MapLayers } from './layers'
import styles from './RouteMap.module.css'

type ProblemState = 'none' | 'conditions' | 'risk'

export interface RouteMapProps {
  shipments: Shipment[]
  selectedId?: string | null
  variantSegments?: string[] | null
  layers?: MapLayers
  problemState?: ProblemState
  onSelect?: (id: string) => void
  viewBox?: string
  ariaLabel: string
  className?: string
  /** view-transition-name для перехода превью → рабочая карта */
  transitionName?: string
}

const RIVER_SEGMENTS = ['lena', 'yana1', 'yana2', 'yana3']

export function SchematicMap({
  shipments,
  selectedId = null,
  variantSegments = null,
  layers = DEFAULT_LAYERS,
  problemState,
  onSelect,
  viewBox = '250 10 680 620',
  ariaLabel,
  className,
  transitionName,
}: RouteMapProps) {
  const selected = shipments.find((s) => s.id === selectedId) ?? null
  const problemSegId = selected?.problemSegmentId
  const effectiveProblem: ProblemState =
    problemState ?? (selected?.problemSegmentId ? 'risk' : 'none')

  const shipmentsAtNode = (nodeId: string) =>
    shipments.filter(
      (s) =>
        s.destinationId === nodeId &&
        (s.status === 'risk' || s.status === 'delayed'),
    ).length

  const backgroundRoutes = layers.routes
    ? Array.from(
        new Set(
          shipments
            .filter((s) => s.id !== selectedId)
            .flatMap((s) => s.segments),
        ),
      )
    : []

  return (
    <div
      className={`${styles.wrap} ${className ?? ''}`}
      style={
        transitionName ? { viewTransitionName: transitionName } : undefined
      }
    >
      <svg
        className={styles.svg}
        viewBox={viewBox}
        role="img"
        aria-label={ariaLabel}
        preserveAspectRatio="xMidYMid meet"
      >
        <defs>
          <linearGradient id="nh-land" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#f6fafd" />
            <stop offset="1" stopColor="#eef4f9" />
          </linearGradient>
          <linearGradient id="nh-sea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#cdeefd" />
            <stop offset="1" stopColor="#e3f6fe" />
          </linearGradient>
          <pattern
            id="nh-grid"
            width="60"
            height="60"
            patternUnits="userSpaceOnUse"
          >
            <path d="M60 0H0V60" fill="none" stroke="#e4ebf2" strokeWidth="1" />
          </pattern>
        </defs>

        {/* Подложка: суша, сетка, море */}
        <rect x="0" y="-100" width="1200" height="900" fill="url(#nh-land)" />
        <rect x="0" y="-100" width="1200" height="900" fill="url(#nh-grid)" />
        <path
          d="M0 -100 H1200 V40 C 1040 70, 930 30, 860 70 C 790 110, 700 70, 655 78 C 600 88, 560 40, 500 52 C 440 64, 400 100, 345 96 C 290 92, 250 60, 180 80 C 110 100, 40 70, 0 90 Z"
          fill="url(#nh-sea)"
        />
        <text x="470" y="34" className={styles.seaLabel}>
          Море Лаптевых
        </text>

        {/* Реки */}
        {RIVER_SEGMENTS.map((id) => (
          <path key={id} d={segmentById(id)!.path} className={styles.river} />
        ))}

        {/* Зимники */}
        {layers.winter &&
          SEGMENTS.filter((s) => s.mode === 'winter_road').map((s) => (
            <path key={s.id} d={s.path} className={styles.winter} />
          ))}

        {/* Маршруты прочих поставок */}
        {backgroundRoutes.map((id) => {
          const seg = segmentById(id)
          if (!seg) return null
          return (
            <path
              key={id}
              d={seg.path}
              className={`${styles.route} ${seg.mode === 'air' ? styles.routeAir : ''}`}
            />
          )
        })}

        {/* Выбранная поставка: плановый маршрут */}
        {selected &&
          selected.segments.map((id) => {
            const seg = segmentById(id)
            if (!seg) return null
            return (
              <path
                key={`sel-${id}`}
                d={seg.path}
                className={`${styles.routeSelected} ${
                  variantSegments ? styles.routeSelectedMuted : ''
                } ${seg.mode === 'air' ? styles.routeAir : ''}`}
              />
            )
          })}

        {/* Модельный вариант */}
        {variantSegments &&
          variantSegments.map((id) => {
            const seg = segmentById(id)
            if (!seg) return null
            return (
              <path
                key={`var-${id}`}
                d={seg.path}
                pathLength={1}
                className={`${styles.variant} ${
                  seg.mode === 'winter_road' ? styles.variantWinter : ''
                }`}
              />
            )
          })}

        {/* Проблемный участок */}
        {layers.problems && problemSegId && effectiveProblem === 'risk' && (
          <path
            d={segmentById(problemSegId)!.path}
            className={styles.problem}
          />
        )}
        {layers.problems &&
          (effectiveProblem === 'risk' || effectiveProblem === 'conditions') &&
          problemSegId && (
            <g
              transform={`translate(${SHOAL.x} ${SHOAL.y})`}
              className={
                effectiveProblem === 'risk'
                  ? styles.shoalRisk
                  : styles.shoalCond
              }
            >
              <circle r="16" className={styles.shoalPulse} />
              <circle r="9" className={styles.shoalDot} />
              <text
                x="-14"
                y="4"
                textAnchor="end"
                className={styles.shoalLabel}
              >
                {effectiveProblem === 'risk'
                  ? 'Перекат: глубина < осадки'
                  : 'Перекат: уровень падает'}
              </text>
            </g>
          )}

        {/* Узлы */}
        {NODES.map((n) => {
          const risky = shipmentsAtNode(n.id)
          const isEnd =
            selected &&
            (selected.destinationId === n.id || selected.originId === n.id)
          const lx = n.label === 'left' ? -14 : n.label === 'right' ? 14 : 0
          const ly = n.label === 'top' ? -14 : n.label === 'bottom' ? 22 : 5
          const anchor =
            n.label === 'left'
              ? 'end'
              : n.label === 'right'
                ? 'start'
                : 'middle'
          return (
            <g key={n.id} transform={`translate(${n.x} ${n.y})`}>
              {n.kind === 'transfer' ? (
                <rect
                  x="-7"
                  y="-7"
                  width="14"
                  height="14"
                  rx="3"
                  className={`${styles.node} ${styles.nodeTransfer} ${isEnd ? styles.nodeActive : ''}`}
                />
              ) : (
                <circle
                  r={
                    n.kind === 'destination'
                      ? 7.5
                      : n.kind === 'origin'
                        ? 8
                        : 5.5
                  }
                  className={`${styles.node} ${styles[`node_${n.kind}`]} ${isEnd ? styles.nodeActive : ''}`}
                />
              )}
              {layers.labels && (
                <text
                  x={lx}
                  y={ly}
                  textAnchor={anchor}
                  className={styles.nodeLabel}
                >
                  {n.name}
                </text>
              )}
              {risky > 0 && layers.problems && (
                <g transform="translate(9 -15)">
                  <circle r="8" className={styles.nodeBadge} />
                  <text
                    y="3.5"
                    textAnchor="middle"
                    className={styles.nodeBadgeText}
                  >
                    {risky}
                  </text>
                </g>
              )}
            </g>
          )
        })}

        {/* Текущее положение грузов */}
        {shipments
          .filter((s) => s.position)
          .map((s) => {
            const tone = STATUS_META[s.status].tone
            const isSel = s.id === selectedId
            const interactive = Boolean(onSelect)
            return (
              <g
                key={`pos-${s.id}`}
                transform={`translate(${s.position!.x} ${s.position!.y})`}
                className={`${styles.cargo} ${styles[`tone_${tone}`]} ${isSel ? styles.cargoSel : ''}`}
                role={interactive ? 'button' : undefined}
                tabIndex={interactive ? 0 : undefined}
                aria-label={
                  interactive
                    ? `${s.id}, ${s.cargo}, ${STATUS_META[s.status].label}`
                    : undefined
                }
                onClick={interactive ? () => onSelect!(s.id) : undefined}
                onKeyDown={
                  interactive
                    ? (e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault()
                          onSelect!(s.id)
                        }
                      }
                    : undefined
                }
              >
                <circle r={isSel ? 15 : 11} className={styles.cargoBg} />
                <path
                  d="M-6 2 l1.5 3 h9 l1.5-3 M-4.5 2 v-3.5 l4.5-2 4.5 2 V2"
                  className={styles.cargoIcon}
                  transform={isSel ? 'scale(1.25)' : undefined}
                />
                {isSel && layers.labels && (
                  <text
                    y="-21"
                    textAnchor="middle"
                    className={styles.cargoLabel}
                  >
                    {s.id}
                  </text>
                )}
              </g>
            )
          })}
        {selected && !selected.position && layers.labels && (
          <text
            x={nodeById(selected.destinationId)!.x + 14}
            y={nodeById(selected.destinationId)!.y + 24}
            className={styles.cargoLabel}
          >
            {selected.id}
          </text>
        )}
      </svg>
    </div>
  )
}
