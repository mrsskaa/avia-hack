import { useState } from 'react'
import { Icon } from '@/components/Icon/Icon'
import { RouteMap } from '@/components/RouteMap/RouteMap'
import type { SavedScenario } from '@/types/northay'
import {
  formatMln,
  formatTons,
  shipmentById,
  variantById,
  variantsFor,
} from '@/utils/northay'
import styles from './App.module.css'

interface ScenariosViewProps {
  scenarios: SavedScenario[]
  onRemove: (id: string) => void
  onOpen: (shipmentId: string, variantId: string) => void
  onGoMap: () => void
}

export function ScenariosView({
  scenarios,
  onRemove,
  onOpen,
  onGoMap,
}: ScenariosViewProps) {
  const [activeId, setActiveId] = useState<string | null>(null)
  const active =
    scenarios.find((s) => s.id === activeId) ?? scenarios[0] ?? null

  if (!active) {
    return (
      <section className={styles.scenarioEmpty}>
        <span className={styles.emptyIcon}>
          <Icon name="scenario" size={28} />
        </span>
        <h1 className={styles.viewTitle}>Сохранённых сценариев пока нет</h1>
        <p>
          Откройте проблемную поставку на карте, выберите вариант корректировки
          и нажмите «Сохранить сценарий». Здесь появится сравнение с исходным
          планом.
        </p>
        <button type="button" className="btn btn-primary" onClick={onGoMap}>
          Разобрать поставку NH-014
        </button>
      </section>
    )
  }

  const shipment = shipmentById(active.shipmentId)!
  const variant = variantById(active.variantId)!
  const base = variantsFor(shipment.id).find((v) => v.kind === 'base')!
  const maxCost = Math.max(base.costMln, variant.costMln) * 1.1

  const rows = [
    {
      label: 'Срок доставки',
      a: base.delivery === 'Под угрозой' ? 'Под угрозой' : base.delivery,
      b: variant.delivery,
      changed: true,
    },
    {
      label: 'Доставлено в навигацию',
      a: `${formatTons(base.waterDelivered)} (прогноз)`,
      b: formatTons(variant.waterDelivered),
      changed: base.waterDelivered !== variant.waterDelivered,
    },
    {
      label: 'Объём и загрузка',
      a: base.volume,
      b: variant.volume,
      changed: base.volume !== variant.volume,
    },
    {
      label: 'Доп. потребность в транспорте',
      a: '—',
      b: variant.resources,
      changed: true,
    },
    {
      label: 'Затронуто поставок',
      a: '1',
      b: String(1 + variant.affects.length),
      changed: variant.affects.length > 0,
    },
    {
      label: 'Оставшиеся риски',
      a: base.constraints[0],
      b: variant.constraints[0],
      changed: true,
    },
  ]

  return (
    <section className={styles.scenarios} aria-labelledby="sc-title">
      <aside className={styles.scList} aria-label="Сохранённые сценарии">
        <h1 id="sc-title" className={styles.viewTitle}>
          Сценарии
        </h1>
        <ul>
          {scenarios.map((sc) => (
            <li key={sc.id}>
              <button
                type="button"
                className={`${styles.scItem} ${sc.id === active.id ? styles.scItemActive : ''}`}
                aria-current={sc.id === active.id ? 'true' : undefined}
                onClick={() => setActiveId(sc.id)}
              >
                <strong>{sc.name}</strong>
                <span>Сохранён {sc.savedAt}</span>
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <div className={styles.scMain}>
        <div className={styles.scHead}>
          <div>
            <span className={styles.savedTag}>
              <Icon name="check" size={14} /> Сохранён {active.savedAt}
            </span>
            <h2 className={styles.scTitle}>{active.name}</h2>
            <p className={styles.note}>
              {shipment.cargo}, {formatTons(shipment.volume)} · одинаковые
              исходные условия: прогноз на 05.08.2026 · демо-данные
            </p>
          </div>
          <div className={styles.scActions}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onOpen(shipment.id, variant.id)}
            >
              Открыть на карте
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => onRemove(active.id)}
            >
              <Icon name="arrowLeft" size={16} /> Вернуться к исходному плану
            </button>
          </div>
        </div>

        <div className={styles.scGrid}>
          <div className={styles.scMaps}>
            <figure>
              <figcaption>Исходный план</figcaption>
              <div className={styles.scMap}>
                <RouteMap
                  shipments={[shipment]}
                  selectedId={shipment.id}
                  ariaLabel="Исходный маршрут"
                  viewBox="300 20 600 560"
                />
              </div>
            </figure>
            <figure>
              <figcaption>
                Сценарий{' '}
                <span className={styles.modelTag}>модельный маршрут</span>
              </figcaption>
              <div className={styles.scMap}>
                <RouteMap
                  shipments={[shipment]}
                  selectedId={shipment.id}
                  variantSegments={variant.segments}
                  ariaLabel={`Маршрут сценария: ${variant.title}`}
                  viewBox="300 20 600 560"
                />
              </div>
            </figure>
          </div>

          <div className={styles.scCost}>
            <p className={styles.blockTitle}>Стоимость, млн ₽ (одна шкала)</p>
            {[
              { label: 'Исходный план', v: base.costMln, cls: styles.barBase },
              {
                label: 'Сценарий',
                v: variant.costMln,
                cls: styles.barScenario,
              },
            ].map((b) => (
              <div key={b.label} className={styles.barRow}>
                <span>{b.label}</span>
                <div className={styles.barTrack}>
                  <span
                    className={b.cls}
                    style={{ width: `${(b.v / maxCost) * 100}%` }}
                  />
                </div>
                <strong>{formatMln(b.v)}</strong>
              </div>
            ))}
            <p className={styles.note}>
              В исходный план не включены затраты на вынужденный зимник или
              авиацию в случае срыва: они не рассчитаны.
            </p>
          </div>
        </div>

        <table className={styles.compare}>
          <thead>
            <tr>
              <th scope="col">Показатель</th>
              <th scope="col">Исходный план</th>
              <th scope="col">Сценарий</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.label}>
                <th scope="row">{r.label}</th>
                <td>{r.a}</td>
                <td className={r.changed ? styles.changed : ''}>
                  {r.b}
                  {r.changed && (
                    <span className="visually-hidden"> (изменено)</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {variant.affects.length > 0 && (
          <div className={styles.affectsBox}>
            <Icon name="alert" size={18} />
            <div>
              <p className={styles.reasonTitle}>
                Ухудшения для других поставок
              </p>
              {variant.affects.map((a) => (
                <p key={a.shipmentId}>
                  {a.shipmentId} ({shipmentById(a.shipmentId)?.cargo}):{' '}
                  {a.change}
                </p>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
