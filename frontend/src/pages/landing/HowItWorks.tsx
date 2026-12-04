import { useRef } from 'react'
import { MapLegend } from '@/components/MapLegend/MapLegend'
import { RouteMap } from '@/components/RouteMap/RouteMap'
import { SHIPMENTS } from '@/data/demo'
import { useActiveStep } from '@/hooks/useActiveStep'
import { segmentById } from '@/utils/northay'
import styles from './Landing.module.css'

const STEPS = [
  {
    title: 'План и факт',
    text: 'Northay собирает плановый маршрут поставки и последние отметки о движении груза.',
    chip: 'Маршрут Якутск → Тикси → Нижнеянск → Батагай',
  },
  {
    title: 'Условия маршрута',
    text: 'Прогноз уровня воды, ледовой обстановки и окон прохода для лимитирующих участков.',
    chip: 'Перекат: прогнозная глубина падает',
  },
  {
    title: 'Проблемные поставки',
    text: 'Если судно не успевает пройти участок до закрытия окна, поставка получает статус риска и объяснение причины.',
    chip: 'NH-014: риск задержки',
  },
  {
    title: 'Сравнение действий',
    text: 'Для поставки предлагаются варианты: ранняя отправка, недогруз и лихтеровка, переход на зимник. У каждого видны срок, стоимость и ограничения.',
    chip: 'Вариант: недогруз и лихтеровка',
  },
]

const NH014 = SHIPMENTS.find((s) => s.id === 'NH-014')!
const LIGHTER = ['lena', 'sea', 'yana1_lighter', 'yana2']

function StoryMap({ step }: { step: number }) {
  return (
    <RouteMap
      shipments={[NH014]}
      selectedId="NH-014"
      problemState={step === 0 ? 'none' : step === 1 ? 'conditions' : 'risk'}
      variantSegments={step === 3 ? LIGHTER : null}
      ariaLabel={`Схема демонстрационной поставки, шаг ${step + 1}: ${STEPS[step].title}`}
      viewBox="300 20 600 600"
    />
  )
}

export function HowItWorks() {
  const ref = useRef<HTMLDivElement>(null)
  const active = useActiveStep(ref)

  return (
    <section className={styles.how} id="how" aria-labelledby="how-title">
      <div className="container">
        <div className={`${styles.sectionHead} reveal`}>
          <span className="eyebrow">Как работает</span>
          <h2 id="how-title" className={styles.h2}>
            От сигнала «отстаём» к конкретному решению
          </h2>
          <p className={styles.lead}>
            Одна поставка, четыре состояния. Схема и данные демонстрационные.
          </p>
        </div>

        <div className={styles.howGrid} ref={ref}>
          <ol className={styles.howSteps}>
            {STEPS.map((s, i) => (
              <li
                key={s.title}
                data-step={i}
                className={`${styles.howStep} ${active === i ? styles.howStepActive : ''}`}
                aria-current={active === i ? 'step' : undefined}
              >
                <span className={styles.howNum}>{i + 1}</span>
                <div>
                  <h3>{s.title}</h3>
                  <p>{s.text}</p>
                  <span className={styles.howChip}>{s.chip}</span>
                </div>
                {/* На мобильном у каждого шага своя схема */}
                <div className={styles.howInlineMap}>
                  <StoryMap step={i} />
                </div>
              </li>
            ))}
          </ol>

          <div className={styles.howSticky}>
            <div className={styles.howMapFrame}>
              <StoryMap step={active} />
              <div className={styles.howMapState} aria-live="polite">
                <span>Шаг {active + 1} из 4</span>
                <strong>{STEPS[active].title}</strong>
              </div>
              <div className={styles.howMapLegend}>
                <MapLegend compact />
              </div>
              <span className={styles.howMapNote}>
                Демо-поставка NH-014 · {segmentById('yana1')!.name}
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
