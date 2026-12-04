import { Icon, type IconName } from '@/components/Icon/Icon'
import { ImagePlaceholder } from '@/components/ImagePlaceholder/ImagePlaceholder'
import styles from './Landing.module.css'

const CHAIN: { icon: IconName; title: string; text: string }[] = [
  {
    icon: 'drop',
    title: 'Меняются условия',
    text: 'Падает уровень воды, раньше встаёт лёд, штормит',
  },
  {
    icon: 'alert',
    title: 'Под риском участок',
    text: 'Судно в грузу не проходит перекат',
  },
  {
    icon: 'clock',
    title: 'Под угрозой поставка',
    text: 'Топливо, продукты или лекарства не успевают',
  },
  {
    icon: 'scenario',
    title: 'План нужно менять',
    text: 'Сроки, загрузку, транспорт или маршрут',
  },
]

export function ProblemSection() {
  return (
    <section className={styles.problem} aria-labelledby="problem-title">
      <div className="container">
        <div className={`${styles.sectionHead} reveal`}>
          <span className="eyebrow">Проблема</span>
          <h2 id="problem-title" className={styles.h2}>
            Условия меняются раньше, чем план
          </h2>
          <p className={styles.lead}>
            План завоза утверждают до начала навигации, а решать приходится по
            ходу сезона. Если отставание замечают поздно, исправить его удаётся
            только дорогой авиацией.
          </p>
        </div>

        <div className={`${styles.problemVisual} reveal`}>
          <ImagePlaceholder
            assetId="CONTEXT-01"
            scene="shoal"
            brief="Мелководный участок северной реки с грузовым судном; без аварий и ЧС"
            className={styles.problemImage}
          />
          <figure className={styles.statCard}>
            <p className={styles.statLabel}>Якутия, навигация 2026</p>
            <div className={styles.statRow}>
              <div>
                <span className={styles.statValue}>93%</span>
                <span className={styles.statText}>
                  плана доставлено в целом
                </span>
              </div>
              <div>
                <span className={styles.statValue}>85%</span>
                <span className={styles.statText}>по топливу</span>
              </div>
              <div>
                <span className={`${styles.statValue} ${styles.statBad}`}>
                  ≈70%
                </span>
                <span className={styles.statText}>на Яне и Индигирке</span>
              </div>
            </div>
            <figcaption className={styles.statSource}>
              Высокий общий процент скрывает провалы отдельных рек и посёлков.
              Источник: итоги навигации Правительства Якутии, RuNews24,
              19.10.2026.
            </figcaption>
          </figure>
        </div>

        <ol className={styles.chain}>
          {CHAIN.map((c, i) => (
            <li
              key={c.title}
              className={`${styles.chainItem} reveal reveal-delay-${i}`}
            >
              <span className={styles.chainIcon}>
                <Icon name={c.icon} size={22} />
              </span>
              <span className={styles.chainStep}>0{i + 1}</span>
              <h3>{c.title}</h3>
              <p>{c.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  )
}
