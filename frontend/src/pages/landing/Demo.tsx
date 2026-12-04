import { useState } from 'react'
import { Icon } from '@/components/Icon'
import { SH, VARS } from '@/data/northway'
import { mln } from '@/lib/format'
import { RouteMap } from '@/map/RouteMap'
import type { PaintOptions } from '@/map/paint'

type Mode = 'base' | 'scn'

const shipment = SH[0]
const [base, , lighter] = VARS['NH-014']

export function Demo() {
  const [mode, setMode] = useState<Mode>('base')
  const scn = mode === 'scn'
  const mapOptions: PaintOptions = {
    sel: 'NH-014',
    list: [shipment],
    alt: scn ? lighter.seg : null,
    badges: false,
    fit: 'sel',
    pad: { tl: [40, 40], br: [40, 40] },
  }

  return (
    <section className="sec demo" id="demo" aria-labelledby="dmTitle">
      <div className="wrap">
        <span className="eyebrow">Демо</span>
        <h2 className="sec-title" id="dmTitle" data-rv>
          Одна поставка. Два&nbsp;исхода.
        </h2>
        <p className="sec-lead" data-rv>
          Переключите, чтобы увидеть, что меняет корректировка. Пример условный,
          данные синтетические.
        </p>
        <div className="demo-card" data-rv>
          <div className="demo-map">
            <RouteMap options={mapOptions} label="Маршрут поставки NH-014" />
          </div>
          <div className="demo-side">
            <div className="seg" role="group" aria-label="Что показать">
              <button aria-pressed={!scn} onClick={() => setMode('base')}>
                Исходный план
              </button>
              <button aria-pressed={scn} onClick={() => setMode('scn')}>
                Со сценарием
              </button>
            </div>
            <div>
              <span className={'badge ' + (scn ? 'b-ok' : 'b-warn')}>
                {scn ? 'Сценарий: успевает' : 'Риск задержки'}
              </span>
              <h3 style={{ marginTop: 10, fontSize: 24 }}>
                NH-014 · Дизельное топливо, 3 200 т
              </h3>
              <p className="note" style={{ marginTop: 4 }}>
                Якутск → Тикси → Нижнеянск → Батагай
              </p>
            </div>
            <div className="kpis2 flip" key={mode}>
              <div className="kp">
                <span>Доставка</span>
                <b className={`${scn ? 'good' : 'bad'} tnum`}>
                  {scn ? lighter.d : 'под угрозой'}
                </b>
              </div>
              <div className="kp">
                <span>Стоимость</span>
                <b className="tnum">{mln(scn ? lighter.c : base.c)}</b>
              </div>
              <div className="kp">
                <span>Доставлено водой</span>
                <b className="tnum">{scn ? '3 200 т' : '0 т'}</b>
              </div>
              <div className="kp">
                <span>Доп. транспорт</span>
                <b>{scn ? '2 лихтера' : '—'}</b>
              </div>
            </div>
            <div className="why">
              {scn ? (
                <>
                  <b>Недогруз и лихтеровка.</b> {lighter.why}
                </>
              ) : (
                <>
                  <b>Почему риск.</b> {shipment.reason}
                </>
              )}
            </div>
            <a
              className="btn btn-primary"
              href="/app?s=NH-014"
              data-open-app
              style={{ alignSelf: 'flex-start' }}
            >
              Разобрать эту поставку{' '}
              <span className="arr">
                <Icon name="arrow" />
              </span>
            </a>
          </div>
        </div>
      </div>
    </section>
  )
}
