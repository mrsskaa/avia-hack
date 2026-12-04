import { useState } from 'react'
import { Link } from 'react-router-dom'
import { RouteMap } from '@/components/RouteMap/RouteMap'
import { SHIPMENTS } from '@/data/demo'
import { formatMln, variantById } from '@/utils/northay'

export function LandingMap({ scenario = false }: { scenario?: boolean }) {
  return (
    <div className="landing-map">
      <RouteMap
        shipments={SHIPMENTS}
        selectedId="NH-014"
        variantSegments={
          scenario ? ['lena', 'sea', 'yana1_lighter', 'yana2'] : null
        }
        ariaLabel="Демонстрационная поставка топлива в Батагай"
      />
    </div>
  )
}

export function LandingDemo() {
  const [scenario, setScenario] = useState(false)
  const chosen = variantById(scenario ? 'v-lighter' : 'v-base')!
  return (
    <section className="sec demo" id="demo" aria-labelledby="dmTitle">
      <div className="wrap">
        <span className="eyebrow">Демо</span>
        <h2 className="sec-title" id="dmTitle">
          Одна поставка. Два исхода.
        </h2>
        <p className="sec-lead">
          Переключите, чтобы увидеть, что меняет корректировка. Пример условный,
          данные синтетические.
        </p>
        <div className="demo-card">
          <div className="demo-map">
            <LandingMap scenario={scenario} />
          </div>
          <div className="demo-side">
            <div className="seg">
              <button
                aria-pressed={!scenario}
                onClick={() => setScenario(false)}
              >
                Исходный план
              </button>
              <button aria-pressed={scenario} onClick={() => setScenario(true)}>
                Со сценарием
              </button>
            </div>
            <div>
              <span className={`badge ${scenario ? 'b-ok' : 'b-warn'}`}>
                {scenario ? 'Модельный сценарий' : 'Риск задержки'}
              </span>
              <h3>NH-014 · Дизельное топливо, 3 200 т</h3>
              <p className="note">Якутск → Тикси → Нижнеянск → Батагай</p>
            </div>
            <div className="kpis2">
              <div>
                <span>Доставка</span>
                <b>{scenario ? '24.08' : 'Под угрозой'}</b>
              </div>
              <div>
                <span>Стоимость</span>
                <b>{formatMln(chosen.costMln)}</b>
              </div>
            </div>
            <div className="why">
              {scenario
                ? 'Недогруз и лихтеровка: 2 100 т танкером и 1 100 т лихтерами. Доступность транспорта и погодные условия требуют подтверждения.'
                : 'Танкер подходит к перекату после закрытия окна прохода. По исходному плану груз не успевает пройти участок.'}
            </div>
            <Link
              className="btn btn-primary"
              to="/app?shipment=NH-014"
              viewTransition
            >
              Разобрать эту поставку
            </Link>
          </div>
        </div>
      </div>
    </section>
  )
}

export function LandingPreview() {
  return (
    <div className="app-mini">
      <div className="mini-top">
        <span className="wm">
          <span className="n">North</span>
          <span className="w">ay</span>
        </span>
        <span>Оперативная карта · демо</span>
      </div>
      <LandingMap />
    </div>
  )
}
