import { SeasonChart } from './SeasonChart'

export function HowItWorks() {
  return (
    <section className="sec" id="how" aria-labelledby="howTitle">
      <div className="wrap">
        <span className="eyebrow">Как работает</span>
        <h2 className="sec-title" id="howTitle" data-rv>
          Увидеть срыв за&nbsp;девять дней, а&nbsp;не&nbsp;в&nbsp;день прохода
        </h2>
        <p className="sec-lead" data-rv>
          Пример одной поставки топлива: 3 200 т в Батагай. Синтетические данные
          на основе ситуации навигации 2026 года на Яне.
        </p>

        <div className="season" id="season">
          <div className="chartcard">
            <h3>Глубина на перекате Нижнеянск — Усть-Куйга</h3>
            <p className="sub">
              Расчётная глубина судового хода, см · синтетический ряд · демо
            </p>
            <SeasonChart />
            <div className="legend-row">
              <span>
                <i></i>Наблюдения
              </span>
              <span>
                <i className="fc"></i>Прогноз
              </span>
              <span>
                <i className="band"></i>Диапазон неопределённости
              </span>
              <span>
                <i className="thr"></i>Осадка танкера в грузу, 290 см
              </span>
            </div>
          </div>
          <div className="season-steps">
            <div className="sstep s1">
              <span className="d tnum">05.08 · сигнал</span>
              <h4>Northway: окно прохода закроется около 14.08</h4>
              <p>
                До закрытия 9 дней. Можно отправить танкер раньше, недогрузить
                или перевалить груз на лихтеры.
              </p>
            </div>
            <div className="sstep s2">
              <span className="d tnum">22.08 · по плану</span>
              <h4>Танкер подходит к перекату — уже поздно</h4>
              <p>
                Глубина ниже осадки на 15–20 см. Без корректировки поставка не
                проходит.
              </p>
            </div>
            <div className="sstep s3">
              <span className="d">после навигации</span>
              <h4>Остаются зимник или авиация</h4>
              <p>Дорого, долго и с риском для запасов котельных.</p>
            </div>
          </div>
        </div>

        <div className="steps" id="steps">
          <div className="steps-line"></div>
          <div className="step">
            <span className="sn">01</span>
            <h3>План и факт</h3>
            <p>План поставок и последние отметки о движении груза.</p>
            <div className="ui">
              <span className="uc on">Бассейн Яны</span>
              <span className="uc">8 поставок</span>
              <span className="uc">навигация 2026</span>
              <span className="uc">отметки: 05.08</span>
            </div>
          </div>
          <div className="step">
            <span className="sn">02</span>
            <h3>Прогноз условий</h3>
            <p>Глубина на перекатах, лёд и окна прохода для каждого судна.</p>
            <div className="ui">
              <svg
                className="mini-spark"
                viewBox="0 0 200 48"
                aria-hidden="true"
              >
                <path
                  d="M0 8 C 40 10, 70 16, 100 22 S 160 34, 200 44"
                  fill="none"
                  stroke="#00B4FB"
                  strokeWidth="3"
                />
                <path d="M0 26 H200" stroke="#E0393F" strokeDasharray="4 4" />
              </svg>
              <span className="uc warn">окно до 14.08</span>
            </div>
          </div>
          <div className="step">
            <span className="sn">03</span>
            <h3>Проблемные поставки</h3>
            <p>Поставка получает статус и понятное объяснение причины.</p>
            <div className="ui">
              <span className="uc bad">NH-021 · задерживается</span>
              <span className="uc warn">NH-014 · риск задержки</span>
              <span className="uc ok">NH-007 · по плану</span>
            </div>
          </div>
          <div className="step">
            <span className="sn">04</span>
            <h3>Сравнение действий</h3>
            <p>Варианты с ценой, сроком и ограничениями. Решает человек.</p>
            <div className="ui">
              <span className="uc on">Ранняя отправка · 14.08</span>
              <span className="uc">Лихтеровка · 24.08</span>
              <span className="uc">Вода + зимник</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
