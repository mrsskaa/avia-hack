import { useState } from 'react'
import { ForecastChart } from '@/components/ForecastChart/ForecastChart'
import { Icon } from '@/components/Icon/Icon'
import { StatusBadge } from '@/components/StatusBadge/StatusBadge'
import { VariantTable } from '@/components/VariantTable/VariantTable'
import { NO_ALTERNATIVE } from '@/data/demo'
import type { Shipment } from '@/types/northay'
import {
  CATEGORY_LABEL,
  MODE_LABEL,
  formatDate,
  formatMln,
  formatTons,
  nodeById,
  segmentById,
  variantsFor,
} from '@/utils/northay'
import type { PanelTab } from './filters'
import styles from './App.module.css'

interface ShipmentPanelProps {
  shipment: Shipment
  tab: PanelTab
  onTab: (t: PanelTab) => void
  onClose: () => void
  chosenVariantId: string | null
  onChooseVariant: (id: string) => void
  onSave: () => void
  isSaved: boolean
}

const TABS: { id: PanelTab; label: string }[] = [
  { id: 'details', label: 'Поставка' },
  { id: 'forecast', label: 'Прогноз условий' },
  { id: 'variants', label: 'Варианты' },
]

export function ShipmentPanel({
  shipment: s,
  tab,
  onTab,
  onClose,
  chosenVariantId,
  onChooseVariant,
  onSave,
  isSaved,
}: ShipmentPanelProps) {
  const variants = variantsFor(s.id)
  return (
    <aside className={styles.panel} aria-label={`Поставка ${s.id}`}>
      <div className={styles.panelHead}>
        <div>
          <p className={styles.panelId}>
            {s.id} <StatusBadge status={s.status} />
          </p>
          <h2 className={styles.panelTitle}>{s.cargo}</h2>
          <p className={styles.panelSub}>
            {nodeById(s.originId)?.name} → {nodeById(s.destinationId)?.name} ·{' '}
            {formatTons(s.volume)}
          </p>
        </div>
        <button type="button" className={styles.iconBtn} onClick={onClose}>
          <Icon name="close" size={18} />
          <span className="visually-hidden">Закрыть карточку поставки</span>
        </button>
      </div>

      <div
        className={styles.panelTabs}
        role="tablist"
        aria-label="Разделы карточки"
      >
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`tabpanel-${t.id}`}
            className={tab === t.id ? styles.panelTabActive : ''}
            onClick={() => onTab(t.id)}
          >
            {t.label}
            {t.id === 'variants' && variants.length > 0 && (
              <span className={styles.tabCount}>{variants.length - 1}</span>
            )}
          </button>
        ))}
      </div>

      <div
        className={styles.panelBody}
        role="tabpanel"
        id={`tabpanel-${tab}`}
        aria-labelledby={`tab-${tab}`}
        key={`${s.id}-${tab}`}
      >
        {tab === 'details' && (
          <Details s={s} onVariants={() => onTab('variants')} />
        )}
        {tab === 'forecast' && <Forecast s={s} />}
        {tab === 'variants' && (
          <Variants
            s={s}
            chosenVariantId={chosenVariantId}
            onChoose={onChooseVariant}
            onSave={onSave}
            isSaved={isSaved}
          />
        )}
      </div>
    </aside>
  )
}

function Details({ s, onVariants }: { s: Shipment; onVariants: () => void }) {
  const late = s.status === 'risk' || s.status === 'delayed'
  return (
    <div className={styles.stack}>
      <dl className={styles.facts}>
        <div>
          <dt>Приоритет</dt>
          <dd>{CATEGORY_LABEL[s.category]}</dd>
        </div>
        <div>
          <dt>Объём</dt>
          <dd>{formatTons(s.volume)}</dd>
        </div>
        <div>
          <dt>Плановая доставка</dt>
          <dd>{formatDate(s.plannedDate)}</dd>
        </div>
        <div>
          <dt>Прогноз доставки</dt>
          <dd className={late ? styles.textBad : ''}>
            {s.forecast.date ? formatDate(s.forecast.date) : 'Не определён'}
          </dd>
        </div>
        <div className={styles.factWide}>
          <dt>Транспорт</dt>
          <dd>
            {MODE_LABEL[s.transport]} · {s.vessel}
          </dd>
        </div>
      </dl>

      {s.riskReason && (
        <div
          className={`${styles.reason} ${s.status === 'delayed' ? styles.reasonBad : ''}`}
        >
          <Icon name="alert" size={18} />
          <div>
            <p className={styles.reasonTitle}>Причина риска</p>
            <p>{s.riskReason}</p>
            {s.problemSegmentId && (
              <p className={styles.reasonSeg}>
                Проблемный участок: {segmentById(s.problemSegmentId)?.name}
              </p>
            )}
          </div>
        </div>
      )}

      {s.status === 'no_data' && (
        <div className={styles.noData}>
          <Icon name="cloudOff" size={18} />
          <p>
            Перевозчик не передавал отметки с {s.dataUpdated}. Риск не
            оценивается: это недостаток данных, а не высокий риск.
          </p>
        </div>
      )}

      <div>
        <h3 className={styles.blockTitle}>Этапы перевозки</h3>
        <ol className={styles.timeline}>
          {s.stages.map((st) => (
            <li key={st.label + st.place} className={styles[`st_${st.state}`]}>
              <span className={styles.tlDot} aria-hidden="true" />
              <div>
                <p className={styles.tlLabel}>
                  {st.label}
                  {st.state === 'current' && (
                    <span className={styles.tlNow}>сейчас</span>
                  )}
                  {st.state === 'risk' && (
                    <span className={styles.tlRisk}>риск</span>
                  )}
                </p>
                <p className={styles.tlMeta}>
                  {st.place} · {st.date}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </div>

      {s.stockNote && <p className={styles.note}>{s.stockNote}</p>}
      <p className={styles.note}>
        Данные актуальны на {s.dataUpdated} · синтетические
      </p>

      {late && (
        <button type="button" className="btn btn-primary" onClick={onVariants}>
          Рассмотреть варианты <Icon name="arrowRight" size={18} />
        </button>
      )}
    </div>
  )
}

function Forecast({ s }: { s: Shipment }) {
  if (!s.problemSegmentId) {
    return (
      <div className={styles.emptyState}>
        <Icon name="check" size={22} />
        <p>
          На маршруте нет лимитирующих участков с прогнозом на ближайшие недели.
        </p>
      </div>
    )
  }
  const pass = s.stages.find((st) => st.state === 'risk')
  return (
    <div className={styles.stack}>
      <ForecastChart
        plannedPass={s.id === 'NH-014' ? '2026-08-22' : '2026-08-10'}
      />
      <div className={styles.callout}>
        <p>
          Показана расчётная глубина судового хода на перекате, а не уровень
          воды на гидропосту. Как пересчитывается одно в другое, задано
          допущением демо.
        </p>
      </div>
      <section className={styles.riskBox} aria-label="Оценка риска поставки">
        <p className={styles.riskBoxLabel}>Оценка риска поставки</p>
        <p className={styles.riskBoxValue}>
          {s.status === 'delayed' ? 'Срыв срока зафиксирован' : 'Риск задержки'}
        </p>
        <ul>
          <li>Окно прохода в грузу (290 см): примерно до 14.08</li>
          <li>Плановый проход участка: {pass?.date ?? '—'}</li>
          <li>Учтены: прогноз глубины, осадка судна, график рейса</li>
        </ul>
      </section>
    </div>
  )
}

function Variants({
  s,
  chosenVariantId,
  onChoose,
  onSave,
  isSaved,
}: {
  s: Shipment
  chosenVariantId: string | null
  onChoose: (id: string) => void
  onSave: () => void
  isSaved: boolean
}) {
  const [asTable, setAsTable] = useState(false)
  const variants = variantsFor(s.id)
  const base = variants.find((v) => v.kind === 'base')

  if (s.status === 'no_data') {
    return (
      <div className={styles.emptyState}>
        <Icon name="cloudOff" size={22} />
        <p>
          Недостаточно данных для расчёта вариантов: нет актуальных отметок о
          положении груза. Запросите отметку у перевозчика и повторите расчёт.
        </p>
      </div>
    )
  }
  if (NO_ALTERNATIVE[s.id]) {
    return (
      <div className={`${styles.emptyState} ${styles.emptyWarn}`}>
        <Icon name="alert" size={22} />
        <p className={styles.emptyTitle}>Выполнимой альтернативы не найдено</p>
        <p>{NO_ALTERNATIVE[s.id]}</p>
      </div>
    )
  }
  if (variants.length === 0) {
    return (
      <div className={styles.emptyState}>
        <Icon name="check" size={22} />
        <p>Отклонений от плана нет — корректировка не требуется.</p>
      </div>
    )
  }

  return (
    <div className={styles.stack}>
      <div className={styles.variantsHead}>
        <p className={styles.note}>
          {variants.length - 1} варианта и исходный план · расчёт на 05.08.2026
        </p>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          aria-pressed={asTable}
          onClick={() => setAsTable((v) => !v)}
        >
          <Icon name={asTable ? 'scenario' : 'table'} size={16} />
          {asTable ? 'Карточки' : 'Таблица'}
        </button>
      </div>

      {asTable ? (
        <VariantTable
          variants={variants}
          selectedId={chosenVariantId}
          onSelect={onChoose}
        />
      ) : (
        <div
          className={styles.variantList}
          role="radiogroup"
          aria-label="Варианты корректировки"
        >
          {variants.map((v) => {
            const sel = v.id === chosenVariantId
            const diff =
              base && v.kind === 'alt' ? v.costMln - base.costMln : null
            return (
              <div
                key={v.id}
                className={`${styles.variant} ${sel ? styles.variantSel : ''} ${
                  v.kind === 'base' ? styles.variantBase : ''
                }`}
              >
                <label className={styles.variantHead}>
                  <input
                    type="radio"
                    name={`variant-${s.id}`}
                    checked={sel}
                    onChange={() => onChoose(v.id)}
                  />
                  <span className={styles.variantTitle}>{v.title}</span>
                  {v.tags.map((t) => (
                    <span key={t} className={styles.variantTag}>
                      {t}
                    </span>
                  ))}
                </label>
                <p className={styles.variantSummary}>{v.summary}</p>
                <dl className={styles.variantFacts}>
                  <div>
                    <dt>Доставка</dt>
                    <dd className={v.kind === 'base' ? styles.textBad : ''}>
                      {v.delivery}
                    </dd>
                  </div>
                  <div>
                    <dt>Стоимость</dt>
                    <dd>
                      {formatMln(v.costMln)}
                      {diff !== null && (
                        <small>
                          {' '}
                          {diff > 0 ? '+' : ''}
                          {diff.toLocaleString('ru-RU', {
                            maximumFractionDigits: 1,
                          })}
                        </small>
                      )}
                    </dd>
                  </div>
                  <div>
                    <dt>Объём</dt>
                    <dd>{v.volume}</dd>
                  </div>
                </dl>
                {sel && (
                  <div className={styles.variantMore}>
                    <p>
                      <b>Почему помогает.</b> {v.why}
                    </p>
                    <p>
                      <b>Ресурсы.</b> {v.resources}
                    </p>
                    <div>
                      <b>Ограничения:</b>
                      <ul>
                        {v.constraints.map((c) => (
                          <li key={c}>{c}</li>
                        ))}
                      </ul>
                    </div>
                    {v.affects.length > 0 && (
                      <p className={styles.affects}>
                        <Icon name="alert" size={16} /> Ухудшение для других
                        поставок:{' '}
                        {v.affects
                          .map((a) => `${a.shipmentId} — ${a.change}`)
                          .join('; ')}
                      </p>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}

      <div className={styles.saveBar}>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onSave}
          disabled={!chosenVariantId || chosenVariantId === base?.id}
        >
          <Icon name={isSaved ? 'check' : 'save'} size={18} />
          {isSaved ? 'Сценарий сохранён' : 'Сохранить сценарий'}
        </button>
        <p className={styles.note}>
          Сохранение не отправляет распоряжения перевозчику.
        </p>
      </div>
    </div>
  )
}
