import { Link } from 'react-router-dom'
import { ImagePlaceholder } from '@/components/ImagePlaceholder/ImagePlaceholder'
import { RouteMap } from '@/components/RouteMap/RouteMap'
import { Logo } from '@/components/Logo/Logo'
import { SHIPMENTS } from '@/data/demo'
import styles from './Landing.module.css'

export function PreviewCta() {
  return (
    <section className={styles.preview} aria-labelledby="preview-title">
      <div className="container">
        <div className={`${styles.previewHead} reveal`}>
          <h2 id="preview-title" className={styles.h2}>
            Посмотрите Northay в работе
          </h2>
          <Link to="/app" viewTransition className="btn btn-primary btn-lg">
            Открыть Northay
          </Link>
        </div>
        <Link
          to="/app"
          viewTransition
          className={`${styles.appFrame} reveal`}
          aria-label="Открыть рабочую карту Northay"
        >
          <div className={styles.appFrameBar} aria-hidden="true">
            <Logo height={16} />
            <span className={styles.appFrameTab}>Оперативная карта</span>
            <span>Поставки</span>
            <span>Сценарии</span>
            <span className={styles.appFrameMeta}>
              Бассейн Яны · 05.08.2026
            </span>
          </div>
          <div className={styles.appFrameBody}>
            <RouteMap
              shipments={SHIPMENTS}
              selectedId="NH-014"
              ariaLabel="Превью рабочей карты Northay"
              transitionName="workspace-map"
            />
            <div className={styles.appFrameList} aria-hidden="true">
              <p>Под риском · 3</p>
              {SHIPMENTS.filter(
                (s) => s.status === 'risk' || s.status === 'delayed',
              ).map((s) => (
                <span key={s.id} className={styles.appFrameRow}>
                  <b>{s.id}</b> {s.group}, {s.volume.toLocaleString('ru-RU')} т
                </span>
              ))}
            </div>
          </div>
        </Link>
      </div>
    </section>
  )
}

export function FinalCta() {
  return (
    <section className={styles.final} aria-labelledby="final-title">
      <div className="container">
        <div className={`${styles.finalFrame} reveal`}>
          <ImagePlaceholder
            assetId="FINAL-01"
            scene="village"
            brief="Небольшой северный посёлок у реки с причалом, панорама 21:9"
            className={styles.finalImage}
            captionPosition="bottom-right"
          />
          <div className={styles.finalContent}>
            <h2 id="final-title" className={styles.finalTitle}>
              Посмотрите, какие решения доступны, когда меняются условия
              доставки
            </h2>
            <Link to="/app" viewTransition className="btn btn-primary btn-lg">
              Открыть Northay
            </Link>
          </div>
        </div>
      </div>
    </section>
  )
}
