import { ForecastChart } from '@/components/ForecastChart/ForecastChart'
import { RouteMap } from '@/components/RouteMap/RouteMap'
import { StatusBadge } from '@/components/StatusBadge/StatusBadge'
import { VariantTable } from '@/components/VariantTable/VariantTable'
import { SHIPMENTS } from '@/data/demo'
import { formatMln, variantById, variantsFor } from '@/utils/northay'
import styles from './Landing.module.css'

const NH014 = SHIPMENTS.find((s) => s.id === 'NH-014')!

function RiskPreview() {
  return (
    <div className={styles.previewRisk}>
      <div className={styles.previewMap}>
        <RouteMap
          shipments={SHIPMENTS.filter((s) => s.position)}
          selectedId="NH-014"
          ariaLabel="Фрагмент карты Northay с выбранной поставкой NH-014"
          viewBox="380 40 480 400"
        />
      </div>
      <div className={styles.previewCard}>
        <div className={styles.previewCardHead}>
          <span className={styles.mono}>NH-014</span>
          <StatusBadge status="risk" />
        </div>
        <p className={styles.previewCardTitle}>{NH014.cargo}</p>
        <dl className={styles.previewDl}>
          <div>
            <dt>Объём</dt>
            <dd>3 200 т · 1-я категория</dd>
          </div>
          <div>
            <dt>План</dt>
            <dd>28.08</dd>
          </div>
        </dl>
        <p className={styles.previewReason}>
          <strong>Причина риска.</strong> Прогнозная глубина на перекате ниже
          осадки танкера в грузу с 14.08.
        </p>
        <ForecastChart compact plannedPass="2026-08-22" />
      </div>
    </div>
  )
}

function ComparePreview() {
  return (
    <div className={styles.previewTable}>
      <VariantTable
        variants={variantsFor('NH-014')}
        selectedId="v-lighter"
        caption="NH-014 · варианты корректировки · демо-данные"
      />
    </div>
  )
}

function PlanPreview() {
  const base = variantById('v-base')!
  const chosen = variantById('v-lighter')!
  const rows = [
    { label: 'Доставка', a: 'под угрозой', b: chosen.delivery },
    { label: 'Доставлено водой', a: '0 т (прогноз)', b: '3 200 т' },
    {
      label: 'Стоимость',
      a: formatMln(base.costMln),
      b: formatMln(chosen.costMln),
    },
    { label: 'Доп. транспорт', a: '—', b: '2 лихтера' },
  ]
  return (
    <div className={styles.previewPlan}>
      <div className={styles.previewPlanHead}>
        <div>
          <span className={styles.previewPlanTag}>
            Сценарий сохранён · 05.08.2026
          </span>
          <p className={styles.previewPlanTitle}>
            NH-014 · лихтеровка в Нижнеянске
          </p>
        </div>
      </div>
      <table className={styles.previewPlanTable}>
        <thead>
          <tr>
            <th scope="col" />
            <th scope="col">Исходный план</th>
            <th scope="col">Сценарий</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.label}>
              <th scope="row">{r.label}</th>
              <td>{r.a}</td>
              <td>
                <strong>{r.b}</strong>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className={styles.previewPlanNote}>
        Сохранение сценария не отправляет распоряжения перевозчику.
      </p>
    </div>
  )
}

const FEATURES = [
  {
    eyebrow: '01',
    title: 'Увидеть риск заранее',
    text: 'Карта показывает, где сейчас груз, какой участок впереди становится непроходимым и сколько дней остаётся до закрытия окна. Причина риска объясняется словами и графиком прогноза.',
    points: [
      'Прогноз условий отдельно от оценки риска',
      'Недостаток данных не путается с высоким риском',
    ],
    preview: <RiskPreview />,
  },
  {
    eyebrow: '02',
    title: 'Сравнить доступные действия',
    text: 'Два-три варианта рядом с исходным планом: что меняется, какой нужен транспорт, когда прибудет груз, сколько это стоит и какие ограничения останутся.',
    points: [
      'Учитывается приоритет грузов 1-й и 2-й категорий',
      'Видно, как вариант влияет на соседние поставки',
    ],
    preview: <ComparePreview />,
  },
  {
    eyebrow: '03',
    title: 'Сохранить понятный план',
    text: 'Выбранный сценарий сравнивается с исходным планом при одинаковых условиях. К нему можно вернуться и показать коллегам.',
    points: [
      'Одинаковые шкалы и единицы',
      'Изменённые параметры отмечены явно',
    ],
    preview: <PlanPreview />,
  },
]

export function Features() {
  return (
    <section
      className={styles.features}
      id="features"
      aria-labelledby="features-title"
    >
      <div className="container">
        <div className={`${styles.sectionHead} reveal`}>
          <span className="eyebrow">Возможности</span>
          <h2 id="features-title" className={styles.h2}>
            Какая поставка под угрозой, почему и что можно сделать
          </h2>
        </div>
        {FEATURES.map((f, i) => (
          <article
            key={f.title}
            className={`${styles.feature} ${i % 2 ? styles.featureReverse : ''}`}
          >
            <div className={`${styles.featureText} reveal`}>
              <span className={styles.featureNum}>{f.eyebrow}</span>
              <h3 className={styles.h3}>{f.title}</h3>
              <p>{f.text}</p>
              <ul>
                {f.points.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
            <div className={`${styles.featureVisual} reveal reveal-delay-1`}>
              {f.preview}
            </div>
          </article>
        ))}
      </div>
    </section>
  )
}
