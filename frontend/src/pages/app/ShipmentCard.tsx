import type { ReactNode } from 'react'
import { Icon } from '@/components/Icon'
import { N, NOALT, ST, VARS } from '@/data/northway'
import type { Shipment } from '@/data/northway'
import { fmt, mln } from '@/lib/format'
import { useApp } from './appContext'
import type { PanelTab } from './appContext'
import { MiniChart } from './MiniChart'
import { StatusBadge } from './StatusBadge'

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
  const attention = s.st === 'risk' || s.st === 'delayed'
  let hero: ReactNode
  if (s.st === 'risk') {
    hero = (
      <div className="hero-stat">
        <Ring frac={9 / 21} color="#F5A524" />
        <span>Окно прохода</span>
        <b>9 дней</b>
        <p>
          Перекат закроется для танкера в грузу около 14.08, а по плану судно
          будет там 22.08.
        </p>
      </div>
    )
  } else if (s.st === 'delayed') {
    hero = (
      <div className="hero-stat bad">
        <span>Срыв срока</span>
        <b>+4 месяца</b>
        <p>
          Остаток 3 300 т ждёт зимника. Плановая доставка 20.09 → прогноз
          20.01.2027.
        </p>
      </div>
    )
  } else if (s.st === 'no_data') {
    hero = (
      <div className="empty">
        <b>
          <Icon name="cloud" /> Недостаточно данных
        </b>
        Перевозчик не передавал отметки с 27.07. Риск не оценивается — это
        пробел в данных, а не высокий риск.
      </div>
    )
  } else {
    hero = (
      <div className="hero-stat ok">
        <span>{ST[s.st][0]}</span>
        <b>{s.st === 'delivered' ? 'Принято ' + s.fc : 'Прогноз ' + s.fc}</b>
        <p>Отклонений от графика нет.</p>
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
      {s.reason && (
        <div className="callout">
          <b>Причина.</b> {s.reason}
        </div>
      )}
      <div className="blk">
        <h4>Этапы перевозки</h4>
        <ol className="tl">
          {s.stages.map(([label, meta, kind]) => (
            <li key={label} className={kind}>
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
      </div>
      {s.id === 'NH-014' && (
        <p className="note">
          Запаса в Батагае хватит примерно до конца января 2027 (допущение демо,
          оценка на 05.08).
        </p>
      )}
      <p className="note">Данные на {s.upd} · синтетические</p>
    </>
  )
}

function ForecastTab({ s }: { s: Shipment }) {
  if (!s.prob) {
    return (
      <Empty icon="check" title="Лимитирующих участков нет">
        На маршруте нет участков с прогнозом, которые угрожают поставке.
      </Empty>
    )
  }
  return (
    <>
      <div className="blk">
        <h4>Глубина на перекате, см</h4>
        <div className="mini-chart">
          <MiniChart passDay={s.id === 'NH-014' ? 38 : 26} />
        </div>
        <div className="legend-row">
          <span>
            <i></i>Наблюдения
          </span>
          <span>
            <i className="fc"></i>Прогноз
          </span>
          <span>
            <i className="thr"></i>290 см
          </span>
        </div>
        <p className="note" style={{ marginTop: 6 }}>
          Участок Нижнеянск — Усть-Куйга · синтетический ряд · обновлено 05.08,
          06:00
        </p>
      </div>
      <div className="riskbox">
        <span>Оценка риска поставки</span>
        <b>{s.st === 'delayed' ? 'Срыв зафиксирован' : 'Риск задержки'}</b>
        <ul>
          <li>Окно в грузу (290 см): примерно до 14.08</li>
          <li>Плановый проход: {s.id === 'NH-014' ? '22.08' : '10.08'}</li>
          <li>Учтены прогноз глубины, осадка и график рейса</li>
        </ul>
      </div>
      <div className="callout">
        Показана расчётная глубина судового хода, а не уровень на гидропосту.
        Пересчёт одного в другое — допущение демо.
      </div>
    </>
  )
}

function VariantsTab({ s }: { s: Shipment }) {
  const { currentVariant, chooseVariant } = useApp()
  const vs = VARS[s.id]
  if (s.st === 'no_data') {
    return (
      <Empty icon="cloud" title="Нельзя рассчитать варианты">
        Нет актуального положения груза. Запросите отметку у перевозчика и
        повторите расчёт.
      </Empty>
    )
  }
  if (NOALT[s.id]) {
    return (
      <Empty tone="bad" icon="alert" title="Выполнимой альтернативы нет">
        {NOALT[s.id]}
      </Empty>
    )
  }
  if (!vs) {
    return (
      <Empty icon="check" title="Корректировка не нужна">
        Поставка идёт по графику.
      </Empty>
    )
  }
  const current = currentVariant(s)
  const base = vs[0]
  return (
    <>
      <p className="note">
        {vs.length - 1} варианта и исходный план · расчёт на 05.08 · выберите,
        чтобы увидеть маршрут
      </p>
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
                <span>К плану</span>
                <b className="tnum">
                  {v.base
                    ? '—'
                    : '+' +
                      (v.c - base.c).toLocaleString('ru-RU', {
                        maximumFractionDigits: 1,
                      })}
                </b>
              </div>
            </div>
            <div className="more">
              <p>
                <b>Почему помогает.</b> {v.why}
              </p>
              <p>
                <b>Ресурсы.</b> {v.res}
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
            </div>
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
  const { ptab, setPtab, select, saved, currentVariant, saveScenario } =
    useApp()
  const vs = VARS[s.id]
  const attention = s.st === 'risk' || s.st === 'delayed'
  const current = currentVariant(s)
  const isSaved = Boolean(
    current && saved.some((x) => x.s === s.id && x.v === current.id),
  )
  const showVariantsFoot =
    ptab === 'vars' &&
    s.st !== 'no_data' &&
    !NOALT[s.id] &&
    Boolean(vs) &&
    Boolean(current)

  return (
    <>
      <div className="cd-h">
        <div>
          <span className="k">
            {s.id} <StatusBadge status={s.st} />
          </span>
          <h3>{s.cargo}</h3>
          <p className="r tnum">
            Якутск → {N[s.to].n} · {fmt(s.v)} т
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
            {key === 'vars' && vs ? ` · ${vs.length - 1}` : ''}
          </button>
        ))}
      </div>
      <div
        className="cd-b flip"
        key={`${s.id}|${ptab}|${current?.id}|${isSaved}`}
      >
        {ptab === 'card' && <SupplyTab s={s} />}
        {ptab === 'fc' && <ForecastTab s={s} />}
        {ptab === 'vars' && <VariantsTab s={s} />}
      </div>
      {ptab === 'card' && attention && (
        <div className="cd-f">
          <button className="btn btn-primary" onClick={() => setPtab('vars')}>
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
            className="btn btn-primary"
            disabled={current.base}
            style={current.base ? { opacity: 0.5 } : undefined}
            onClick={() => saveScenario(s)}
          >
            <Icon name={isSaved ? 'check' : 'save'} />{' '}
            {isSaved ? 'Сценарий сохранён' : 'Сохранить сценарий'}
          </button>
          <p className="note" style={{ textAlign: 'center' }}>
            Сохранение не отправляет распоряжения перевозчику
          </p>
        </div>
      )}
    </>
  )
}
