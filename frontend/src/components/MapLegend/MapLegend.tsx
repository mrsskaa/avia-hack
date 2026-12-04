import styles from './MapLegend.module.css'

interface MapLegendProps {
  showVariant?: boolean
  compact?: boolean
}

export function MapLegend({
  showVariant = true,
  compact = false,
}: MapLegendProps) {
  return (
    <div className={`${styles.legend} ${compact ? styles.compact : ''}`}>
      <p className={styles.title}>Обозначения</p>
      <ul>
        <li>
          <span className={`${styles.line} ${styles.plan}`} />
          Плановый маршрут
        </li>
        {showVariant && (
          <li>
            <span className={`${styles.line} ${styles.variant}`} />
            Модельный вариант
          </li>
        )}
        <li>
          <span className={`${styles.line} ${styles.problem}`} />
          Проблемный участок
        </li>
        <li>
          <span className={`${styles.line} ${styles.winter}`} />
          Зимник
        </li>
        <li>
          <span className={`${styles.shape} ${styles.transfer}`} />
          Пункт перевалки
        </li>
        <li>
          <span className={`${styles.shape} ${styles.dest}`} />
          Пункт назначения
        </li>
        <li>
          <span className={`${styles.shape} ${styles.cargo}`} />
          Последняя отметка груза
        </li>
      </ul>
      <p className={styles.note}>Схема условная, масштаб не соблюдён</p>
    </div>
  )
}
