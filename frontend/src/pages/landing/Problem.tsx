import type { CSSProperties } from 'react'
import { Icon } from '@/components/Icon'

export function Problem() {
  return (
    <section className="sec problem" id="problem" aria-labelledby="prTitle">
      <div
        className="glow"
        style={{
          width: '560px',
          height: '560px',
          right: '-160px',
          top: '-120px',
          background: '#00B4FB',
        }}
      ></div>
      <div className="wrap" style={{ position: 'relative' }}>
        <div className="pr-grid">
          <div data-rv>
            <span className="eyebrow">Проблема</span>
            <h2 className="sec-title" id="prTitle">
              93% — звучит хорошо. Пока не посмотришь на&nbsp;реку.
            </h2>
            <p className="sec-lead">
              Средний процент по региону скрывает провалы отдельных рек и
              посёлков. Если отставание заметили поздно, исправить его можно
              только дорогой авиацией.
            </p>
          </div>
          <figure className="bars" data-rv style={{ margin: '0' }}>
            <div className="bars-h">
              <b>Якутия, навигация 2026 · доставлено от плана</b>
              <span className="demo-tag">данные кейса</span>
            </div>
            <div className="bar">
              <span>Анабар</span>
              <div className="tr">
                <i style={{ '--v': '100%' } as CSSProperties}></i>
              </div>
              <b className="tnum">100%</b>
            </div>
            <div className="bar">
              <span>Республика в целом</span>
              <div className="tr">
                <i style={{ '--v': '93%' } as CSSProperties}></i>
              </div>
              <b className="tnum">93%</b>
            </div>
            <div className="bar mid">
              <span>Топливо</span>
              <div className="tr">
                <i style={{ '--v': '85%' } as CSSProperties}></i>
              </div>
              <b className="tnum">85%</b>
            </div>
            <div className="bar hot">
              <span>Яна</span>
              <div className="tr">
                <i style={{ '--v': '70%' } as CSSProperties}></i>
              </div>
              <b className="tnum">≈70%</b>
            </div>
            <div className="bar hot">
              <span>Индигирка</span>
              <div className="tr">
                <i style={{ '--v': '70%' } as CSSProperties}></i>
              </div>
              <b className="tnum">≈70%</b>
            </div>
            <figcaption className="bars-src">
              Источник: итоги навигации Правительства Якутии, RuNews24,
              19.10.2026. Маловодье: даже порожние суда не прошли перекаты на
              Яне и Индигирке.
            </figcaption>
          </figure>
        </div>
        <ol className="chain" data-rv>
          <li>
            <span className="ic">
              <Icon name="drop" />
            </span>
            <h3>Меняются условия</h3>
            <p>Падает вода на перекатах, раньше встаёт лёд, штормит</p>
          </li>
          <li>
            <span className="ic">
              <Icon name="alert" />
            </span>
            <h3>Закрывается участок</h3>
            <p>Судно в грузу уже не проходит лимитирующий перекат</p>
          </li>
          <li>
            <span className="ic">
              <Icon name="clock" />
            </span>
            <h3>Опаздывает поставка</h3>
            <p>Топливо, продукты и лекарства не успевают к сроку</p>
          </li>
          <li>
            <span className="ic">
              <Icon name="plane" />
            </span>
            <h3>Остаётся авиация</h3>
            <p>В Эвенкии продукты везли самолётами, цены выросли на 343%</p>
          </li>
        </ol>
      </div>
    </section>
  )
}
