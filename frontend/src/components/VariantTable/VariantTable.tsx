import type { Variant } from '@/types/northay'
import { formatMln } from '@/utils/northay'
import styles from './VariantTable.module.css'

interface VariantTableProps {
  variants: Variant[]
  selectedId: string | null
  onSelect?: (id: string) => void
  caption?: string
}

export function VariantTable({
  variants,
  selectedId,
  onSelect,
  caption = 'Сравнение вариантов (демо-данные)',
}: VariantTableProps) {
  const base = variants.find((v) => v.kind === 'base')
  return (
    <div className={styles.scroll}>
      <table className={styles.table}>
        <caption className={styles.caption}>{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Вариант</th>
            <th scope="col">Транспорт</th>
            <th scope="col">Объём</th>
            <th scope="col">Доставка</th>
            <th scope="col">Стоимость</th>
            <th scope="col">Ограничения</th>
          </tr>
        </thead>
        <tbody>
          {variants.map((v) => {
            const selected = v.id === selectedId
            const diff =
              base && v.kind === 'alt' ? v.costMln - base.costMln : null
            return (
              <tr
                key={v.id}
                className={`${selected ? styles.selected : ''} ${onSelect ? styles.clickable : ''}`}
                onClick={onSelect ? () => onSelect(v.id) : undefined}
                aria-selected={onSelect ? selected : undefined}
              >
                <th scope="row">
                  {onSelect ? (
                    <label className={styles.radio}>
                      <input
                        type="radio"
                        name="variant-table"
                        checked={selected}
                        onChange={() => onSelect(v.id)}
                      />
                      <span>{v.title}</span>
                    </label>
                  ) : (
                    v.title
                  )}
                  {v.tags.length > 0 && (
                    <span className={styles.tags}>
                      {v.tags.map((t) => (
                        <span key={t} className={styles.tag}>
                          {t}
                        </span>
                      ))}
                    </span>
                  )}
                </th>
                <td>{v.transport}</td>
                <td>{v.volume}</td>
                <td className={v.kind === 'base' ? styles.bad : styles.strong}>
                  {v.delivery}
                </td>
                <td>
                  <span className={styles.strong}>{formatMln(v.costMln)}</span>
                  {diff !== null && (
                    <span className={styles.diff}>
                      {diff > 0 ? '+' : ''}
                      {diff.toLocaleString('ru-RU', {
                        maximumFractionDigits: 1,
                      })}{' '}
                      к плану
                    </span>
                  )}
                </td>
                <td className={styles.constraints}>{v.constraints[0]}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
