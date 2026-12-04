import { Icon } from '@/components/Icon'
import { RouteMap } from '@/map/RouteMap'
import type { PaintOptions } from '@/map/paint'

const BENTO_MAP: PaintOptions = {
  sel: 'NH-014',
  badges: false,
  compact: true,
  fit: 'sel',
  pad: { tl: [20, 20], br: [280, 20] },
}

export function Features() {
  return (
    <section
      className="sec"
      id="features"
      aria-labelledby="ftTitle"
      style={{ paddingTop: '0' }}
    >
      <div className="wrap">
        <span className="eyebrow">Возможности</span>
        <h2 className="sec-title" id="ftTitle" data-rv>
          Какая поставка под угрозой, почему и&nbsp;что делать
        </h2>
        <div className="bento">
          <article className="bc bc-map" data-rv>
            <span className="num">01 · УВИДЕТЬ РИСК</span>
            <h3>Карта показывает не только где груз, но и что впереди</h3>
            <p>
              Проблемный участок, причина и сколько дней осталось до закрытия
              окна прохода.
            </p>
            <div className="mapbox">
              <RouteMap
                options={BENTO_MAP}
                label="Фрагмент карты Northway с поставкой NH-014"
              />
              <div className="float-card">
                <span className="badge b-warn">Риск задержки</span>
                <b style={{ marginTop: '8px' }}>NH-014 · дизельное топливо</b>
                <span className="note">
                  Окно прохода закроется через 9 дней
                </span>
              </div>
            </div>
          </article>
          <article className="bc bc-cmp" data-rv>
            <span className="num">02 · СРАВНИТЬ ВАРИАНТЫ</span>
            <h3>Два-три действия рядом с исходным планом</h3>
            <p>
              Срок, стоимость, нужный транспорт и влияние на соседние поставки.
            </p>
            <div
              className="vlist"
              role="table"
              aria-label="Варианты NH-014, демо"
            >
              <div className="vrow vhead" role="row">
                <span role="columnheader">Вариант</span>
                <span role="columnheader">Срок</span>
                <span role="columnheader">Стоимость</span>
              </div>
              <div className="vrow" role="row">
                <span role="cell">
                  <b>Исходный план</b>
                  <small>проход переката 22.08</small>
                </span>
                <span role="cell" className="vd bad">
                  под угрозой
                </span>
                <span role="cell" className="tnum">
                  96,4 млн ₽
                </span>
              </div>
              <div className="vrow sel" role="row">
                <span role="cell">
                  <b>Ранняя отправка</b>
                  <small>выход из Тикси 06.08</small>
                </span>
                <span role="cell" className="vd">
                  <span className="tag">14.08</span>
                </span>
                <span role="cell" className="tnum">
                  98,9 млн ₽<small>+2,5 к плану</small>
                </span>
              </div>
              <div className="vrow" role="row">
                <span role="cell">
                  <b>Недогруз и лихтеровка</b>
                  <small>2 лихтера в Нижнеянске</small>
                </span>
                <span role="cell" className="vd">
                  24.08
                </span>
                <span role="cell" className="tnum">
                  109,7 млн ₽<small>+13,3 к плану</small>
                </span>
              </div>
            </div>
          </article>
          <article className="bc bc-honest" data-rv>
            <span className="num">03 · ЧЕСТНЫЕ СТАТУСЫ</span>
            <h3>«Нет данных» — это не «высокий риск»</h3>
            <p>
              Northway различает прогноз, факт, допущения и пробелы в данных.
            </p>
            <div className="statuses">
              <div className="stl">
                <span className="badge b-bad">Задерживается</span>срыв срока уже
                зафиксирован
              </div>
              <div className="stl">
                <span className="badge b-warn">Риск задержки</span>прогноз
                показывает угрозу
              </div>
              <div className="stl">
                <span className="badge b-none">Недостаточно данных</span>нет
                отметок 9 дней
              </div>
            </div>
          </article>
          <article className="bc bc-plan" data-rv>
            <span className="num">04 · СОХРАНИТЬ ПЛАН</span>
            <h3>Сценарий против исходного плана — на одной шкале</h3>
            <p>
              Сохранение не отправляет распоряжения перевозчику: решение
              остаётся за человеком.
            </p>
            <div className="cmpgrid">
              <div className="cmpcol">
                <span>Исходный план</span>
                <b>Под угрозой</b>
                <small>0 т водой (прогноз)</small>
              </div>
              <div className="arr2">
                <Icon name="right" />
              </div>
              <div className="cmpcol good">
                <span>Сценарий</span>
                <b>14.08</b>
                <small>3 200 т до ледостава · +2,5 млн ₽</small>
              </div>
            </div>
          </article>
        </div>
      </div>
    </section>
  )
}
