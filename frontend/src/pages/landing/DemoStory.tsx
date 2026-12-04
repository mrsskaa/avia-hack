import { useState } from 'react'
import { Link } from 'react-router-dom'
import { RouteMap } from '@/components/RouteMap/RouteMap'
import { SHIPMENTS } from '@/data/demo'
import { formatMln, formatTons, variantById } from '@/utils/northay'
import styles from './Landing.module.css'

const NH014 = SHIPMENTS.find((s) => s.id === 'NH-014')!

const TIMELINE = [
  { date: '22.07', text: 'Танкер вышел из Якутска по плану' },
  {
    date: '05.08',
    text: 'Прогноз: глубина на перекате ниже осадки в грузу с 14.08',
  },
  { date: '05.08', text: 'Northay предлагает 3 варианта' },
  { date: '05.08', text: 'Выбрана лихтеровка: доставка 24.08' },
]

export function DemoStory() {
  const [mode, setMode] = useState<'plan' | 'scenario'>('plan')
  const base = variantById('v-base')!
  const chosen = variantById('v-lighter')!
  const v = mode === 'plan' ? base : chosen

  return (
    <section className={styles.demo} id="demo" aria-labelledby="demo-title">
      <div className="container">
        <div className={`${styles.sectionHead} reveal`}>
          <span className="eyebrow">Демо-история</span>
          <h2 id="demo-title" className={styles.h2}>
            Одна поставка топлива: от риска до решения
          </h2>
          <p className={styles.lead}>
            Условный пример на синтетических данных. Northay не гарантирует
            доставку, а показывает доступные варианты и их последствия.
          </p>
        </div>

        <div className={`${styles.demoGrid} reveal`}>
          <ol className={styles.demoTimeline}>
            {TIMELINE.map((t, i) => (
              <li key={i}>
                <span className={styles.demoDate}>{t.date}</span>
                <span>{t.text}</span>
              </li>
            ))}
          </ol>

          <div className={styles.demoCard}>
            <div className={styles.demoHead}>
              <div>
                <p className={styles.demoTitle}>NH-014 · {NH014.cargo}</p>
                <p className={styles.demoMeta}>
                  {formatTons(NH014.volume)} · Якутск → Батагай · демо-данные
                </p>
              </div>
              <div
                className={styles.segmented}
                role="radiogroup"
                aria-label="Что показать"
              >
                <button
                  type="button"
                  role="radio"
                  aria-checked={mode === 'plan'}
                  className={mode === 'plan' ? styles.segActive : ''}
                  onClick={() => setMode('plan')}
                >
                  Исходный план
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={mode === 'scenario'}
                  className={mode === 'scenario' ? styles.segActive : ''}
                  onClick={() => setMode('scenario')}
                >
                  Сценарий
                </button>
              </div>
            </div>

            <div className={styles.demoMap}>
              <RouteMap
                shipments={[NH014]}
                selectedId="NH-014"
                problemState="risk"
                variantSegments={mode === 'scenario' ? chosen.segments : null}
                ariaLabel={
                  mode === 'plan'
                    ? 'Исходный маршрут NH-014 через проблемный перекат'
                    : 'Модельный вариант NH-014: недогруз танкера и лихтеровка в Нижнеянске'
                }
                viewBox="300 20 600 520"
              />
            </div>

            <dl className={styles.demoMetrics} aria-live="polite">
              <div>
                <dt>Дата доставки</dt>
                <dd className={mode === 'plan' ? styles.bad : ''}>
                  {v.delivery}
                </dd>
              </div>
              <div>
                <dt>Стоимость</dt>
                <dd>{formatMln(v.costMln)}</dd>
              </div>
              <div>
                <dt>Решение</dt>
                <dd className={styles.small}>{v.summary}</dd>
              </div>
            </dl>

            <Link
              to="/app?shipment=NH-014"
              viewTransition
              className={`btn btn-secondary ${styles.demoCta}`}
            >
              Разобрать эту поставку
            </Link>
          </div>
        </div>
      </div>
    </section>
  )
}
