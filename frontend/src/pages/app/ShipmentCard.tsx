import type { ReactNode } from 'react'
import { Icon } from '@/components/Icon'
import { ST } from '@/data/northway'
import type { Shipment } from '@/data/northway'
import { daysBetween, dm, fmt, mln } from '@/lib/format'
import { useApp } from './appContext'
import type { PanelTab } from './appContext'
import { MiniChart } from './MiniChart'
import { ShipmentAssistant } from './ShipmentAssistant'
import { StatusBadge } from './StatusBadge'

const CAUSE_RU = {
  water: 'маловодье',
  ice: 'ледостав',
  water_and_ice: 'маловодье и ледостав',
} as const

function Ring({ frac, color }: { frac: number; color: string }) {
  const r = 26
  const c = 2 * Math.PI * r
  return (
    <svg className="ring" viewBox="0 0 64 64">
      <circle
        cx="32"
        cy="32"
        r={r}
        fill="none"
        stroke="rgba(255,255,255,.6)"
        strokeWidth="7"
      />
      <circle
        cx="32"
        cy="32"
        r={r}
        fill="none"
        stroke={color}
        strokeWidth="7"
        strokeLinecap="round"
        strokeDasharray={`${c * frac} ${c}`}
        transform="rotate(-90 32 32)"
      />
    </svg>
  )
}

function Empty({
  tone,
  icon,
  title,
  children,
}: {
  tone?: 'bad'
  icon?: 'cloud' | 'check' | 'alert'
  title: string
  children: ReactNode
}) {
  return (
    <div className={tone ? `empty ${tone}` : 'empty'}>
      <b>
        {icon && <Icon name={icon} />} {title}
      </b>
      {children}
    </div>
  )
}

function SupplyTab({ s }: { s: Shipment }) {
  const { asOf, detailState } = useApp()
  const attention = s.st === 'risk' || s.st === 'delayed'
  const nowStage = s.stages.find(([, , kind]) => kind === 'now')?.[0]
  let hero: ReactNode
  if (s.statusCause === 'finance') {
    hero = (
      <div className="hero-stat">
        <span>Готовность к отгрузке</span>
        <b>Финансовый риск</b>
        <p>{s.reason}</p>
      </div>
    )
  } else if (s.st === 'risk') {
    const days = s.windowCloses ? daysBetween(asOf, s.windowCloses) : null
    hero = (
      <div className="hero-stat">
        {days !== null && (
          <Ring frac={Math.max(0, Math.min(1, days / 21))} color="#F5A524" />
        )}
        <span>Окно прохода</span>
        <b>
          {days === null
            ? 'запас мал'
            : days >= 0
              ? `${days} ${days === 1 ? 'день' : days < 5 ? 'дня' : 'дней'}`
              : 'закрыто'}
        </b>
        <p>{s.reason}</p>
      </div>
    )
  } else if (s.st === 'delayed') {
    const late = s.completion && s.due ? daysBetween(s.due, s.completion) : null
    hero = (
      <div className="hero-stat bad">
        <span>Срыв срока</span>
        <b>{late !== null ? `+${late} дн.` : 'проход невозможен'}</b>
        <p>{s.reason}</p>
      </div>
    )
  } else if (s.st === 'no_data') {
    hero = (
      <div className="empty">
        <b>
          <Icon name="cloud" /> Недостаточно данных
        </b>
        {s.reason}
      </div>
    )
  } else {
    hero = (
      <div className="hero-stat ok">
        <span>{ST[s.st][0]}</span>
        <b>{s.st === 'delivered' ? 'Принято ' + s.fc : 'Прогноз ' + s.fc}</b>
        <p>{s.reason || 'Отклонений от графика нет.'}</p>
      </div>
    )
  }

  return (
    <>
      {hero}
      <div className="facts">
        <div className="fact">
          <span>Приоритет</span>
          <b>{s.cat}-я категория</b>
        </div>
        <div className="fact">
          <span>Объём</span>
          <b className="tnum">{fmt(s.v)} т</b>
        </div>
        <div className="fact">
          <span>План</span>
          <b className="tnum">{s.plan}</b>
        </div>
        <div className="fact">
          <span>Прогноз</span>
          <b
            className="tnum"
            style={attention ? { color: 'var(--bad)' } : undefined}
          >
            {s.fc}
          </b>
        </div>
        <div className="fact w">
          <span>Транспорт</span>
          <b>
            {s.mode} · {s.tr}
          </b>
        </div>
      </div>
      <details className="fold">
        <summary>
          Этапы перевозки
          {nowStage && <small>сейчас: {nowStage}</small>}
        </summary>
        {!s.stages.length && detailState === 'loading' && (
          <div className="skel"></div>
        )}
        {detailState === 'error' && (
          <p className="note">Этапы не загрузились: сервер не ответил.</p>
        )}
        <ol className="tl">
          {s.stages.map(([label, meta, kind], i) => (
            <li key={`${i}-${label}`} className={kind}>
              <span className="dt2"></span>
              <span>
                <b>
                  {label}
                  {kind === 'now' && <span className="tag-now">сейчас</span>}
                  {kind === 'risk' && <span className="tag-risk">риск</span>}
                </b>
                <small>{meta}</small>
              </span>
            </li>
          ))}
        </ol>
        {s.note && <p className="note">{s.note}</p>}
        <p className="note">
          Последняя отметка {s.upd}, срез на {dm(asOf)}, синтетические данные
        </p>
      </details>
    </>
  )
}

function ForecastTab({ s }: { s: Shipment }) {
  const { forecast, forecastState, retry } = useApp()
  if (forecastState === 'loading' || (forecastState === 'idle' && !forecast)) {
    return <div className="skel"></div>
  }
  if (forecastState === 'error' || !forecast) {
    return (
      <Empty tone="bad" icon="cloud" title="Прогноз не загрузился">
        Сервер не ответил. Это техническая ошибка, а не высокий риск.
        <br />
        <button
          className="btn btn-outline btn-sm"
          style={{ marginTop: 10 }}
          onClick={retry}
        >
          Повторить
        </button>
      </Empty>
    )
  }
  const radar = (
    <div className="blk">
      <h4>
        {forecast.low_water_signals?.some((s) => s.mode === 'water_and_ice')
          ? 'ML-прогноз окна навигации (вода и лёд)'
          : 'ML-прогноз маловодья'}
      </h4>
      {forecast.low_water_signals?.length ? (
        forecast.low_water_signals.map((signal) => (
          <p key={signal.point_id}>
            <b>{signal.name}</b> · {dm(signal.as_of)} ·{' '}
            {signal.level === 'alarm'
              ? 'Тревога'
              : signal.level === 'watch'
                ? 'Внимание'
                : 'Норма'}
            {signal.cause ? ` · причина: ${CAUSE_RU[signal.cause]}` : ''}
            <br />
            {signal.horizons
              .map(
                (h) =>
                  `${h.horizon_days} дней: ${h.probability.toLocaleString('ru-RU', { style: 'percent', maximumFractionDigits: 2 })}`,
              )
              .join(' · ')}
          </p>
        ))
      ) : (
        <p>Для оставшегося маршрута на эту дату сигнал отсутствует.</p>
      )}
    </div>
  )
  if (!forecast.leg_id) {
    return (
      <>
        {radar}
        <Empty icon="check" title="Лимитирующих участков нет">
          На оставшемся маршруте нет участков, где проверяется глубина.
        </Empty>
      </>
    )
  }
  const series = forecast.segments.find((x) => x.availability === 'ok')
  const missing = forecast.segments.filter((x) => x.availability !== 'ok')
  const issued = series?.issued_at
  return (
    <>
      {radar}
      <div className="blk">
        <h4>Демонстрационная глубина: {forecast.leg_name}, см</h4>
        {series ? (
          <div className="mini-chart">
            <MiniChart
              points={series.points}
              threshold={forecast.threshold_cm}
              passDate={forecast.planned_passage_on}
              windowCloses={forecast.window_closes_on}
            />
          </div>
        ) : (
          <Empty icon="cloud" title="Нет прогноза">
            {missing[0]?.reason || 'Для участка нет ни измерений, ни прогноза.'}
          </Empty>
        )}
        <div className="legend-row">
          <span>
            <i></i>Измерения
          </span>
          <span>
            <i className="fc"></i>Прогноз
          </span>
          {forecast.threshold_cm !== null && (
            <span>
              <i className="thr"></i>
              {Math.round(forecast.threshold_cm)} см
            </span>
          )}
        </div>
        <p className="note" style={{ marginTop: 6 }}>
          Участок {series?.segment_id ?? '—'} · {series?.source}{' '}
          {series?.version} · выпуск {issued ? dm(issued) + ', 06:00' : '—'}
        </p>
      </div>
      <details className="fold">
        <summary>Как оценили риск</summary>
        <div className="riskbox">
          <span>Оценка риска поставки</span>
          <b>{ST[s.st][0]}</b>
          <ul>
            {forecast.draft_cm !== null && (
              <li>
                Осадка {Math.round(forecast.draft_cm)} см + запас ={' '}
                {Math.round(forecast.threshold_cm ?? 0)} см
              </li>
            )}
            {forecast.window_closes_on && (
              <li>Окно для этого судна: до {dm(forecast.window_closes_on)}</li>
            )}
            {forecast.planned_passage_on && (
              <li>Проход по плану: {dm(forecast.planned_passage_on)}</li>
            )}
            <li>Вероятности не показываем: вероятностной модели пока нет</li>
          </ul>
        </div>
        {missing.map((m) => (
          <div key={m.segment_id} className="callout">
            {m.segment_id}: {m.reason}
          </div>
        ))}
        <p className="note">
          Показана доступная глубина судового хода из синтетического ряда, а не
          уровень на гидропосту.
        </p>
      </details>
    </>
  )
}

function VariantsTab({ s }: { s: Shipment }) {
  const { currentVariant, chooseVariant, calc, calcState, variants, retry } =
    useApp()
  if (calcState === 'loading' || (calcState === 'idle' && !calc)) {
    return (
      <>
        <p className="note">Расчёт вариантов на сервере…</p>
        <div className="skel"></div>
        <div className="skel"></div>
      </>
    )
  }
  if (calcState === 'error' || !calc) {
    return (
      <Empty tone="bad" icon="cloud" title="Расчёт не выполнен">
        Сервер не ответил. Варианты не подставляются, повторите запрос.
        <br />
        <button
          className="btn btn-outline btn-sm"
          style={{ marginTop: 10 }}
          onClick={retry}
        >
          Повторить
        </button>
      </Empty>
    )
  }
  if (calc.result_status === 'insufficient_data') {
    return (
      <Empty icon="cloud" title="Нельзя рассчитать варианты">
        {calc.reason} Запросите данные и повторите расчёт.
      </Empty>
    )
  }
  if (calc.result_status === 'no_feasible_alternative') {
    return (
      <>
        <Empty tone="bad" icon="alert" title="Выполнимой альтернативы нет">
          {calc.reason}
        </Empty>
        <div className="blk">
          <h4>Что проверили</h4>
          <ul className="note">
            {calc.rejected.map((r, i) => (
              <li key={i}>
                <b>{r.title}.</b> {r.reason}
              </li>
            ))}
          </ul>
        </div>
      </>
    )
  }
  if (!variants) {
    return (
      <Empty icon="check" title="Корректировка не нужна">
        {s.st === 'delivered'
          ? 'Груз доставлен.'
          : 'Исходный план выполним в срок.'}
      </Empty>
    )
  }
  const vs = variants
  const current = currentVariant(s)
  const base = vs[0]
  return (
    <>
      <p className="note">
        {vs.length - 1} {vs.length - 1 === 1 ? 'вариант' : 'варианта'} и
        исходный план · расчёт на {dm(calc.as_of)} · {calc.algorithm_version}
      </p>
      {calc.tradeoff && <div className="callout">{calc.tradeoff}</div>}
      {vs.map((v) => {
        const selected = current?.id === v.id
        return (
          <div
            key={v.id}
            className={`var ${v.base ? 'base' : ''} ${selected ? 'sel' : ''}`}
            role="radio"
            aria-checked={selected}
            tabIndex={0}
            onClick={() => chooseVariant(s.id, v.id)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault()
                chooseVariant(s.id, v.id)
              }
            }}
          >
            <div className="vh1">
              <span className="rd"></span>
              <span className="vt">{v.t}</span>
              {(v.tags ?? []).map((t) => (
                <span key={t} className="vtag">
                  {t}
                </span>
              ))}
            </div>
            <p className="vs">{v.s}</p>
            <div className="vk">
              <div>
                <span>Доставка</span>
                <b className={`${v.base ? 'bad' : ''} tnum`}>{v.d}</b>
              </div>
              <div>
                <span>Стоимость</span>
                <b className="tnum">{mln(v.c)}</b>
              </div>
              <div>
                <span>К сроку</span>
                <b className="tnum">
                  {v.base ? '—' : fmt(Math.round(v.byDue ?? 0)) + ' т'}
                </b>
              </div>
            </div>
            <details
              className="more"
              onClick={(e) => e.stopPropagation()}
              onKeyDown={(e) => e.stopPropagation()}
            >
              <summary>Подробнее</summary>
              <p>
                <b>Почему помогает.</b> {v.why}
              </p>
              <p>
                <b>Ресурсы.</b> {v.res}
              </p>
              <p>
                <b>Объём.</b> {v.vol}
                {base.c === null && !v.base
                  ? ' · стоимость исходного плана при срыве не рассчитана'
                  : ''}
              </p>
              <ul>
                {v.lim.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ul>
              {v.aff && (
                <div className="aff">
                  <Icon name="alert" />
                  {v.aff}
                </div>
              )}
            </details>
          </div>
        )
      })}
    </>
  )
}

const TAB_LABELS: [PanelTab, string][] = [
  ['card', 'Поставка'],
  ['fc', 'Прогноз'],
  ['vars', 'Варианты'],
]

export function ShipmentCard({ s }: { s: Shipment }) {
  const {
    ptab,
    setPtab,
    select,
    saved,
    currentVariant,
    saveScenario,
    calc,
    variants,
    asOf,
  } = useApp()
  const attention = s.st === 'risk' || s.st === 'delayed'
  const current = currentVariant(s)
  const isSaved = Boolean(
    current &&
    calc &&
    saved.some(
      (x) => x.canDelete && x.calculationId === calc.id && x.v === current.id,
    ),
  )
  const showVariantsFoot =
    ptab === 'vars' && Boolean(variants) && Boolean(current)

  return (
    <>
      <div className="cd-h">
        <div>
          <span className="k">
            {s.id} <StatusBadge status={s.st} />
          </span>
          <h3>{s.cargo}</h3>
          <p className="r tnum">
            Якутск → {s.toName ?? s.to} · {fmt(s.v)} т
          </p>
        </div>
        <button
          className="ibtn"
          aria-label="Закрыть карточку"
          onClick={() => select(null)}
        >
          <Icon name="x" />
        </button>
      </div>
      <div className="ptabs" role="tablist">
        {TAB_LABELS.map(([key, label]) => (
          <button
            key={key}
            role="tab"
            aria-selected={ptab === key}
            onClick={() => setPtab(key)}
          >
            {label}
            {key === 'vars' && variants ? ` · ${variants.length - 1}` : ''}
          </button>
        ))}
      </div>
      <div className="cd-b">
        <div className="flip shipment-tab-content" key={`${s.id}|${ptab}`}>
          {ptab === 'card' && <SupplyTab s={s} />}
          {ptab === 'fc' && <ForecastTab s={s} />}
          {ptab === 'vars' && <VariantsTab s={s} />}
        </div>
        <ShipmentAssistant
          key={`${s.id}|${asOf}`}
          shipmentId={s.id}
          asOf={asOf}
          calculationId={
            calc?.shipment_id === s.id && calc.as_of === asOf ? calc.id : null
          }
          variantId={current?.id}
        />
      </div>
      {ptab === 'card' && attention && (
        <div className="cd-f">
          <button className="btn btn-outline" onClick={() => setPtab('vars')}>
            Рассмотреть варианты{' '}
            <span className="arr">
              <Icon name="right" />
            </span>
          </button>
        </div>
      )}
      {showVariantsFoot && current && (
        <div className="cd-f">
          <button
            className="btn btn-outline"
            disabled={current.base}
            style={current.base ? { opacity: 0.5 } : undefined}
            onClick={() => saveScenario(s)}
          >
            {isSaved ? 'Сценарий сохранён' : 'Сохранить сценарий'}{' '}
            <span className="arr">
              <Icon name={isSaved ? 'check' : 'save'} />
            </span>
          </button>
          <p className="note" style={{ textAlign: 'center' }}>
            Сохранение не отправляет распоряжения перевозчику и не меняет план
          </p>
        </div>
      )}
    </>
  )
}
