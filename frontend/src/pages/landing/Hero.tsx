import { Link } from 'react-router-dom'
import { ImagePlaceholder } from '@/components/ImagePlaceholder/ImagePlaceholder'
import { StatusBadge } from '@/components/StatusBadge/StatusBadge'
import styles from './Landing.module.css'

export function Hero() {
  return (
    <section className={styles.hero} id="about" aria-labelledby="hero-title">
      <div className={`container ${styles.heroGrid}`}>
        <div className={styles.heroText}>
          <span className={`eyebrow ${styles.heroIn} ${styles.d0}`}>
            Северный завоз · корректировка логистики
          </span>
          <h1
            id="hero-title"
            className={`${styles.heroTitle} ${styles.heroIn} ${styles.d1}`}
          >
            Условия меняются. <span>План поставок — тоже.</span>
          </h1>
          <p className={`${styles.heroLead} ${styles.heroIn} ${styles.d2}`}>
            Northay помогает заранее увидеть угрозу срыва северного завоза и
            сравнить варианты доставки по срокам, стоимости и ограничениям.
          </p>
          <div
            className={`${styles.heroActions} ${styles.heroIn} ${styles.d3}`}
          >
            <Link to="/app" viewTransition className="btn btn-primary btn-lg">
              Открыть Northay
            </Link>
            <a href="#how" className="btn btn-secondary btn-lg">
              Как это работает
            </a>
          </div>
        </div>

        <div className={styles.heroScene}>
          <div className={styles.heroMedia}>
            <ImagePlaceholder
              assetId="HERO-01"
              scene="river"
              brief="Грузовая баржа на широкой северной реке, вид с высокого берега; спокойная область слева"
              className={styles.heroImage}
              captionPosition="top-right"
            />
            {/* Метафорический маршрут — не текущее положение реального груза */}
            <svg
              className={styles.heroRoute}
              viewBox="0 0 600 520"
              aria-hidden="true"
              preserveAspectRatio="none"
            >
              <path
                d="M40 470 C 140 420, 180 330, 260 300 S 420 250, 470 150 S 540 70, 570 40"
                pathLength={1}
                className={styles.heroRoutePath}
              />
              {[
                [40, 470],
                [260, 300],
                [470, 150],
                [570, 40],
              ].map(([cx, cy], i) => (
                <circle
                  key={cx}
                  cx={cx}
                  cy={cy}
                  r="7"
                  className={styles.heroRouteDot}
                  style={{ animationDelay: `${900 + i * 180}ms` }}
                />
              ))}
            </svg>
          </div>
          <div className={styles.heroCard} aria-hidden="true">
            <div className={styles.heroCardTop}>
              <span className={styles.heroCardId}>NH-014 · демо</span>
              <StatusBadge status="risk" />
            </div>
            <p className={styles.heroCardTitle}>Дизельное топливо, 3 200 т</p>
            <p className={styles.heroCardMeta}>Якутск → Батагай · план 28.08</p>
            <div className={styles.heroCardBar}>
              <span style={{ width: '46%' }} />
            </div>
            <p className={styles.heroCardHint}>
              3 варианта доставки готовы к сравнению
            </p>
          </div>
        </div>
      </div>
    </section>
  )
}
