import { useRef, type CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import { ForecastChart } from '@/components/ForecastChart/ForecastChart'
import { LandingDemo, LandingMap, LandingPreview } from './ReferenceWidgets'
import { useLandingMotion } from '@/hooks/useLandingMotion'
import './ReferenceLanding.css'

export function ReferenceLanding() {
  const ref = useRef<HTMLDivElement>(null)
  useLandingMotion(ref)
  return (
    <div ref={ref} className="northay-landing ready">
      <svg
        width="0"
        height="0"
        style={{ position: 'absolute' } as CSSProperties}
        aria-hidden="true"
      >
        <defs>
          <symbol id="i-arrow" viewBox="0 0 24 24">
            <path d="M7 17L17 7M8 7h9v9"></path>
          </symbol>
          <symbol id="i-right" viewBox="0 0 24 24">
            <path d="M5 12h14M13 6l6 6-6 6"></path>
          </symbol>
          <symbol id="i-left" viewBox="0 0 24 24">
            <path d="M19 12H5M11 6l-6 6 6 6"></path>
          </symbol>
          <symbol id="i-ship" viewBox="0 0 24 24">
            <path d="M3 17l2 3h14l2-3M5 17v-6l7-3 7 3v6M12 4v4M9 6h6"></path>
          </symbol>
          <symbol id="i-ice" viewBox="0 0 24 24">
            <path d="M12 2v20M4 7l16 10M20 7L4 17M9 3l3 3 3-3M9 21l3-3 3 3"></path>
          </symbol>
          <symbol id="i-truck" viewBox="0 0 24 24">
            <path d="M3 6h11v10H3zM14 10h4l3 3v3h-7"></path>
            <circle cx="7" cy="18" r="2"></circle>
            <circle cx="17" cy="18" r="2"></circle>
          </symbol>
          <symbol id="i-plane" viewBox="0 0 24 24">
            <path d="M10.5 3.5h2l1 6 6 3v2l-6-1.5-.5 4 2 1.5v1.5l-3.5-1-3.5 1v-1.5l2-1.5-.5-4-6 1.5v-2l6-3z"></path>
          </symbol>
          <symbol id="i-crane" viewBox="0 0 24 24">
            <path d="M4 21V5l14-2v4M4 5h17M18 7v5M16 12h4v3h-4zM2 21h8"></path>
          </symbol>
          <symbol id="i-drop" viewBox="0 0 24 24">
            <path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"></path>
          </symbol>
          <symbol id="i-alert" viewBox="0 0 24 24">
            <path d="M12 3l10 18H2zM12 10v5M12 18h.01"></path>
          </symbol>
          <symbol id="i-clock" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="9"></circle>
            <path d="M12 7v5l3 2"></path>
          </symbol>
          <symbol id="i-split" viewBox="0 0 24 24">
            <path d="M6 3v6a6 6 0 0 0 6 6h6M18 3v12M15 18l3 3 3-3"></path>
          </symbol>
          <symbol id="i-map" viewBox="0 0 24 24">
            <path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14"></path>
          </symbol>
          <symbol id="i-table" viewBox="0 0 24 24">
            <path d="M3 5h18v14H3zM3 10h18M3 15h18M9 5v14"></path>
          </symbol>
          <symbol id="i-flask" viewBox="0 0 24 24">
            <path d="M9 3h6M10 3v6L4 19a1.5 1.5 0 0 0 1.3 2h13.4a1.5 1.5 0 0 0 1.3-2L14 9V3M7 14h10"></path>
          </symbol>
          <symbol id="i-search" viewBox="0 0 24 24">
            <circle cx="11" cy="11" r="8"></circle>
            <path d="M21 21l-4.3-4.3"></path>
          </symbol>
          <symbol id="i-x" viewBox="0 0 24 24">
            <path d="M6 6l12 12M18 6L6 18"></path>
          </symbol>
          <symbol id="i-check" viewBox="0 0 24 24">
            <path d="M5 12.5l4.5 4.5L19 7.5"></path>
          </symbol>
          <symbol id="i-save" viewBox="0 0 24 24">
            <path d="M5 3h11l3 3v15H5zM8 3v6h8V3M8 21v-7h8v7"></path>
          </symbol>
          <symbol id="i-plus" viewBox="0 0 24 24">
            <path d="M12 5v14M5 12h14"></path>
          </symbol>
          <symbol id="i-minus" viewBox="0 0 24 24">
            <path d="M5 12h14"></path>
          </symbol>
          <symbol id="i-target" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="8"></circle>
            <circle cx="12" cy="12" r="3"></circle>
            <path d="M12 2v3M12 19v3M2 12h3M19 12h3"></path>
          </symbol>
          <symbol id="i-layers" viewBox="0 0 24 24">
            <path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"></path>
          </symbol>
          <symbol id="i-cloud" viewBox="0 0 24 24">
            <path d="M3 3l18 18M7 18h10a4 4 0 0 0 1.6-7.7A6 6 0 0 0 8 7.2M5.3 9.6A4.5 4.5 0 0 0 7 18"></path>
          </symbol>
          <symbol id="i-cal" viewBox="0 0 24 24">
            <path d="M4 5h16v16H4zM4 10h16M8 3v4M16 3v4"></path>
          </symbol>
          <symbol id="i-info" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="9"></circle>
            <path d="M12 11v6M12 7.5h.01"></path>
          </symbol>
          <symbol id="i-box" viewBox="0 0 24 24">
            <path d="M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10"></path>
          </symbol>
          <symbol id="i-med" viewBox="0 0 24 24">
            <rect x="4" y="4" width="16" height="16" rx="4"></rect>
            <path d="M12 8v8M8 12h8"></path>
          </symbol>
          <symbol id="i-filter" viewBox="0 0 24 24">
            <path d="M4 5h16l-6 8v5l-4 2v-7z"></path>
          </symbol>
          <symbol id="i-pin" viewBox="0 0 24 24">
            <path d="M12 22s7-6.5 7-12a7 7 0 1 0-14 0c0 5.5 7 12 7 12z"></path>
            <circle cx="12" cy="10" r="2.5"></circle>
          </symbol>
        </defs>
      </svg>
      <header className="lp-header on-dark" id="lpHeader">
        <a className="wm" href="#top" aria-label="Northay — в начало">
          <span className="n">{'North'}</span>
          <span className="w">{'ay'}</span>
        </a>
        <nav className="lp-nav" aria-label="Основная навигация">
          <a className="nl" href="#problem">
            {'Проблема'}
          </a>
          <a className="nl" href="#how">
            {'Как работает'}
          </a>
          <a className="nl" href="#features">
            {'Возможности'}
          </a>
          <a className="nl" href="#demo">
            {'Демо'}
          </a>
          <Link
            className="btn btn-primary btn-sm"
            to="/app"
            data-open-app=""
            viewTransition
          >
            {'Открыть Northay '}
            <span className="arr">
              <svg className="i">
                <use href="#i-arrow"></use>
              </svg>
            </span>
          </Link>
        </nav>
      </header>
      <main id="main">
        <section className="hero" id="top" aria-labelledby="heroTitle">
          <div className="hero-media">
            <img src="/images/northay-hero.jpg" alt="" fetchPriority="high" />
          </div>
          <svg
            className="hero-trace"
            viewBox="0 0 1440 900"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path
              pathLength="1"
              d="M1440 140 C 1260 200, 1180 300, 1080 380 S 900 520, 860 640 S 820 820, 760 900"
            ></path>
            <circle cx="1080" cy="380" r="7"></circle>
            <circle cx="905" cy="560" r="7"></circle>
            <circle cx="812" cy="760" r="7"></circle>
          </svg>
          <div className="hero-inner">
            <span className="eyebrow">
              {'Северный завоз · корректировка логистики'}
            </span>
            <h1 className="hero-title" id="heroTitle">
              <span className="ln">
                <span>{'Условия меняются.'}</span>
              </span>
              <span className="ln acc">
                <span>{'План поставок — тоже.'}</span>
              </span>
            </h1>
            <p className="hero-lead">
              {
                'Northay заранее показывает, какая поставка в северный посёлок может не успеть, и сравнивает варианты доставки по срокам, стоимости и ограничениям.'
              }
            </p>
            <div className="hero-cta">
              <Link
                className="btn btn-primary"
                to="/app"
                data-open-app=""
                viewTransition
              >
                {'Открыть Northay '}
                <span className="arr">
                  <svg className="i">
                    <use href="#i-arrow"></use>
                  </svg>
                </span>
              </Link>
              <a className="btn btn-glass" href="#how">
                {'Как это работает'}
              </a>
            </div>
            <div className="hero-facts" aria-label="Масштаб северного завоза">
              <span>
                <b className="tnum">{'2,9 тыс.'}</b>
                {'населённых пунктов'}
              </span>
              <span>
                <b className="tnum">{'2,1 млн'}</b>
                {'жителей'}
              </span>
              <span>
                <b className="tnum">{'≈ 4 млн т'}</b>
                {'грузов в год'}
                <small>{'Справка КРДВ, EastRussia'}</small>
              </span>
            </div>
          </div>
          <a className="hero-scroll" href="#problem">
            <i></i>
            {'Листайте'}
          </a>
        </section>
        <section className="sec problem" id="problem" aria-labelledby="prTitle">
          <div
            className="glow"
            style={
              {
                width: '560px',
                height: '560px',
                right: '-160px',
                top: '-120px',
                background: '#00B4FB',
              } as CSSProperties
            }
          ></div>
          <div
            className="wrap"
            style={{ position: 'relative' } as CSSProperties}
          >
            <div className="pr-grid">
              <div data-rv="">
                <span className="eyebrow">{'Проблема'}</span>
                <h2 className="sec-title" id="prTitle">
                  {'93% — звучит хорошо. Пока не посмотришь на реку.'}
                </h2>
                <p className="sec-lead">
                  {
                    'Средний процент по региону скрывает провалы отдельных рек и посёлков. Если отставание заметили поздно, исправить его можно только дорогой авиацией.'
                  }
                </p>
              </div>
              <figure
                className="bars"
                data-rv=""
                style={{ margin: '0' } as CSSProperties}
              >
                <div className="bars-h">
                  <b>{'Якутия, навигация 2026 · доставлено от плана'}</b>
                  <span className="demo-tag">{'данные кейса'}</span>
                </div>
                <div className="bar">
                  <span>{'Анабар'}</span>
                  <div className="tr">
                    <i style={{ '-V': '100%' } as CSSProperties}></i>
                  </div>
                  <b className="tnum">{'100%'}</b>
                </div>
                <div className="bar">
                  <span>{'Республика в целом'}</span>
                  <div className="tr">
                    <i style={{ '-V': '93%' } as CSSProperties}></i>
                  </div>
                  <b className="tnum">{'93%'}</b>
                </div>
                <div className="bar mid">
                  <span>{'Топливо'}</span>
                  <div className="tr">
                    <i style={{ '-V': '85%' } as CSSProperties}></i>
                  </div>
                  <b className="tnum">{'85%'}</b>
                </div>
                <div className="bar hot">
                  <span>{'Яна'}</span>
                  <div className="tr">
                    <i style={{ '-V': '70%' } as CSSProperties}></i>
                  </div>
                  <b className="tnum">{'≈70%'}</b>
                </div>
                <div className="bar hot">
                  <span>{'Индигирка'}</span>
                  <div className="tr">
                    <i style={{ '-V': '70%' } as CSSProperties}></i>
                  </div>
                  <b className="tnum">{'≈70%'}</b>
                </div>
                <figcaption className="bars-src">
                  {
                    'Источник: итоги навигации Правительства Якутии, RuNews24, 19.10.2026. Маловодье: даже порожние суда не прошли перекаты на Яне и Индигирке.'
                  }
                </figcaption>
              </figure>
            </div>
            <ol className="chain" data-rv="">
              <li>
                <span className="ic">
                  <svg className="i">
                    <use href="#i-drop"></use>
                  </svg>
                </span>
                <h3>{'Меняются условия'}</h3>
                <p>{'Падает вода на перекатах, раньше встаёт лёд, штормит'}</p>
              </li>
              <li>
                <span className="ic">
                  <svg className="i">
                    <use href="#i-alert"></use>
                  </svg>
                </span>
                <h3>{'Закрывается участок'}</h3>
                <p>{'Судно в грузу уже не проходит лимитирующий перекат'}</p>
              </li>
              <li>
                <span className="ic">
                  <svg className="i">
                    <use href="#i-clock"></use>
                  </svg>
                </span>
                <h3>{'Опаздывает поставка'}</h3>
                <p>{'Топливо, продукты и лекарства не успевают к сроку'}</p>
              </li>
              <li>
                <span className="ic">
                  <svg className="i">
                    <use href="#i-plane"></use>
                  </svg>
                </span>
                <h3>{'Остаётся авиация'}</h3>
                <p>
                  {'В Эвенкии продукты везли самолётами, цены выросли на 343%'}
                </p>
              </li>
            </ol>
          </div>
        </section>
        <div className="stage">
          <section className="sec" id="how" aria-labelledby="howTitle">
            <div className="wrap">
              <span className="eyebrow">{'Как работает'}</span>
              <h2 className="sec-title" id="howTitle" data-rv="">
                {'Увидеть срыв за девять дней, а не в день прохода'}
              </h2>
              <p className="sec-lead" data-rv="">
                {
                  'Пример одной поставки топлива: 3 200 т в Батагай. Синтетические данные на основе ситуации навигации 2026 года на Яне.'
                }
              </p>
              <div className="season" id="season">
                <div className="chartcard">
                  <h3>{'Глубина на перекате Нижнеянск — Усть-Куйга'}</h3>
                  <p className="sub">
                    {
                      'Расчётная глубина судового хода, см · синтетический ряд · демо'
                    }
                  </p>
                  <ForecastChart />
                  <div className="legend-row">
                    <span>
                      <i></i>
                      {'Наблюдения'}
                    </span>
                    <span>
                      <i className="fc"></i>
                      {'Прогноз'}
                    </span>
                    <span>
                      <i className="band"></i>
                      {'Диапазон неопределённости'}
                    </span>
                    <span>
                      <i className="thr"></i>
                      {'Осадка танкера в грузу, 290 см'}
                    </span>
                  </div>
                </div>
                <div className="season-steps">
                  <div className="sstep s1">
                    <span className="d tnum">{'05.08 · сигнал'}</span>
                    <h4>{'Northay: окно прохода закроется около 14.08'}</h4>
                    <p>
                      {
                        'До закрытия 9 дней. Можно отправить танкер раньше, недогрузить или перевалить груз на лихтеры.'
                      }
                    </p>
                  </div>
                  <div className="sstep s2">
                    <span className="d tnum">{'22.08 · по плану'}</span>
                    <h4>{'Танкер подходит к перекату — уже поздно'}</h4>
                    <p>
                      {
                        'Глубина ниже осадки на 15–20 см. Без корректировки поставка не проходит.'
                      }
                    </p>
                  </div>
                  <div className="sstep s3">
                    <span className="d">{'после навигации'}</span>
                    <h4>{'Остаются зимник или авиация'}</h4>
                    <p>{'Дорого, долго и с риском для запасов котельных.'}</p>
                  </div>
                </div>
              </div>
              <div className="steps" id="steps">
                <div className="steps-line"></div>
                <div className="step">
                  <span className="sn">{'01'}</span>
                  <h3>{'План и факт'}</h3>
                  <p>{'План поставок и последние отметки о движении груза.'}</p>
                  <div className="ui">
                    <span className="uc on">{'Бассейн Яны'}</span>
                    <span className="uc">{'8 поставок'}</span>
                    <span className="uc">{'навигация 2026'}</span>
                    <span className="uc">{'отметки: 05.08'}</span>
                  </div>
                </div>
                <div className="step">
                  <span className="sn">{'02'}</span>
                  <h3>{'Прогноз условий'}</h3>
                  <p>
                    {
                      'Глубина на перекатах, лёд и окна прохода для каждого судна.'
                    }
                  </p>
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
                      ></path>
                      <path
                        d="M0 26 H200"
                        stroke="#E0393F"
                        strokeDasharray="4 4"
                      ></path>
                    </svg>
                    <span className="uc warn">{'окно до 14.08'}</span>
                  </div>
                </div>
                <div className="step">
                  <span className="sn">{'03'}</span>
                  <h3>{'Проблемные поставки'}</h3>
                  <p>
                    {'Поставка получает статус и понятное объяснение причины.'}
                  </p>
                  <div className="ui">
                    <span className="uc bad">{'NH-021 · задерживается'}</span>
                    <span className="uc warn">{'NH-014 · риск задержки'}</span>
                    <span className="uc ok">{'NH-007 · по плану'}</span>
                  </div>
                </div>
                <div className="step">
                  <span className="sn">{'04'}</span>
                  <h3>{'Сравнение действий'}</h3>
                  <p>
                    {
                      'Варианты с ценой, сроком и ограничениями. Решает человек.'
                    }
                  </p>
                  <div className="ui">
                    <span className="uc on">{'Ранняя отправка · 14.08'}</span>
                    <span className="uc">{'Лихтеровка · 24.08'}</span>
                    <span className="uc">{'Вода + зимник'}</span>
                  </div>
                </div>
              </div>
            </div>
          </section>
          <section
            className="sec"
            id="features"
            aria-labelledby="ftTitle"
            style={{ paddingTop: '0' } as CSSProperties}
          >
            <div className="wrap">
              <span className="eyebrow">{'Возможности'}</span>
              <h2 className="sec-title" id="ftTitle" data-rv="">
                {'Какая поставка под угрозой, почему и что делать'}
              </h2>
              <div className="bento">
                <article className="bc bc-map" data-rv="">
                  <span className="num">{'01 · УВИДЕТЬ РИСК'}</span>
                  <h3>
                    {'Карта показывает не только где груз, но и что впереди'}
                  </h3>
                  <p>
                    {
                      'Проблемный участок, причина и сколько дней осталось до закрытия окна прохода.'
                    }
                  </p>
                  <div className="mapbox">
                    <LandingMap />
                    <div className="float-card">
                      <span className="badge b-warn">{'Риск задержки'}</span>
                      <b style={{ marginTop: '8px' } as CSSProperties}>
                        {'NH-014 · дизельное топливо'}
                      </b>
                      <span className="note">
                        {'Окно прохода закроется через 9 дней'}
                      </span>
                    </div>
                  </div>
                </article>
                <article className="bc bc-cmp" data-rv="">
                  <span className="num">{'02 · СРАВНИТЬ ВАРИАНТЫ'}</span>
                  <h3>{'Два-три действия рядом с исходным планом'}</h3>
                  <p>
                    {
                      'Срок, стоимость, нужный транспорт и влияние на соседние поставки.'
                    }
                  </p>
                  <div
                    className="vlist"
                    role="table"
                    aria-label="Варианты NH-014, демо"
                  >
                    <div className="vrow vhead" role="row">
                      <span role="columnheader">{'Вариант'}</span>
                      <span role="columnheader">{'Срок'}</span>
                      <span role="columnheader">{'Стоимость'}</span>
                    </div>
                    <div className="vrow" role="row">
                      <span role="cell">
                        <b>{'Исходный план'}</b>
                        <small>{'проход переката 22.08'}</small>
                      </span>
                      <span role="cell" className="vd bad">
                        {'под угрозой'}
                      </span>
                      <span role="cell" className="tnum">
                        {'96,4 млн ₽'}
                      </span>
                    </div>
                    <div className="vrow sel" role="row">
                      <span role="cell">
                        <b>{'Ранняя отправка'}</b>
                        <small>{'выход из Тикси 06.08'}</small>
                      </span>
                      <span role="cell" className="vd">
                        <span className="tag">{'14.08'}</span>
                      </span>
                      <span role="cell" className="tnum">
                        {'98,9 млн ₽'}
                        <small>{'+2,5 к плану'}</small>
                      </span>
                    </div>
                    <div className="vrow" role="row">
                      <span role="cell">
                        <b>{'Недогруз и лихтеровка'}</b>
                        <small>{'2 лихтера в Нижнеянске'}</small>
                      </span>
                      <span role="cell" className="vd">
                        {'24.08'}
                      </span>
                      <span role="cell" className="tnum">
                        {'109,7 млн ₽'}
                        <small>{'+13,3 к плану'}</small>
                      </span>
                    </div>
                  </div>
                </article>
                <article className="bc bc-honest" data-rv="">
                  <span className="num">{'03 · ЧЕСТНЫЕ СТАТУСЫ'}</span>
                  <h3>{'«Нет данных» — это не «высокий риск»'}</h3>
                  <p>
                    {
                      'Northay различает прогноз, факт, допущения и пробелы в данных.'
                    }
                  </p>
                  <div className="statuses">
                    <div className="stl">
                      <span className="badge b-bad">{'Задерживается'}</span>
                      {'срыв срока уже зафиксирован'}
                    </div>
                    <div className="stl">
                      <span className="badge b-warn">{'Риск задержки'}</span>
                      {'прогноз показывает угрозу'}
                    </div>
                    <div className="stl">
                      <span className="badge b-none">
                        {'Недостаточно данных'}
                      </span>
                      {'нет отметок 9 дней'}
                    </div>
                  </div>
                </article>
                <article className="bc bc-plan" data-rv="">
                  <span className="num">{'04 · СОХРАНИТЬ ПЛАН'}</span>
                  <h3>{'Сценарий против исходного плана — на одной шкале'}</h3>
                  <p>
                    {
                      'Сохранение не отправляет распоряжения перевозчику: решение остаётся за человеком.'
                    }
                  </p>
                  <div className="cmpgrid">
                    <div className="cmpcol">
                      <span>{'Исходный план'}</span>
                      <b>{'Под угрозой'}</b>
                      <small>{'0 т водой (прогноз)'}</small>
                    </div>
                    <div className="arr2">
                      <svg className="i">
                        <use href="#i-right"></use>
                      </svg>
                    </div>
                    <div className="cmpcol good">
                      <span>{'Сценарий'}</span>
                      <b>{'14.08'}</b>
                      <small>{'3 200 т до ледостава · +2,5 млн ₽'}</small>
                    </div>
                  </div>
                </article>
              </div>
            </div>
          </section>
        </div>
        <LandingDemo />
        <section className="sec pv-sec" id="preview" aria-labelledby="pvTitle">
          <div
            className="glow"
            style={
              {
                width: '520px',
                height: '520px',
                left: '-200px',
                top: '40px',
                background: '#1EAFF7',
                opacity: '.25',
              } as CSSProperties
            }
          ></div>
          <div
            className="wrap"
            style={{ position: 'relative' } as CSSProperties}
          >
            <div className="pv-head">
              <div>
                <span className="eyebrow">{'Рабочее место'}</span>
                <h2 className="sec-title" id="pvTitle" data-rv="">
                  {'Вся навигация — на одной карте'}
                </h2>
              </div>
              <div>
                <p className="sec-lead" data-rv="">
                  {
                    'Поставки слева, карта в центре, разбор и варианты справа, сезон — на шкале внизу.'
                  }
                </p>
              </div>
            </div>
            <div className="pv-stage" id="pvStage">
              <div className="pv-glow"></div>
              <Link
                className="pv-frame"
                id="pvFrame"
                to="/app"
                data-open-app=""
                aria-label="Открыть Northay"
                viewTransition
              >
                <LandingPreview />
              </Link>
              <Link
                className="btn btn-primary pv-cta"
                to="/app"
                data-open-app=""
                viewTransition
              >
                {'Открыть Northay '}
                <span className="arr">
                  <svg className="i">
                    <use href="#i-arrow"></use>
                  </svg>
                </span>
              </Link>
            </div>
          </div>
        </section>
        <section className="sec" style={{ paddingTop: '0' } as CSSProperties}>
          <div className="wrap">
            <div className="final" data-rv="">
              <svg
                className="final-art"
                viewBox="0 0 800 560"
                preserveAspectRatio="xMaxYMid slice"
                aria-hidden="true"
              >
                <path
                  d="M820 40 C 640 120, 640 260, 520 320 S 300 420, 260 600"
                  fill="none"
                  stroke="rgba(255,255,255,.55)"
                  strokeWidth="2.5"
                ></path>
                <path
                  d="M820 220 C 700 260, 660 360, 560 400 S 420 520, 400 600"
                  fill="none"
                  stroke="rgba(255,255,255,.28)"
                  strokeWidth="1.5"
                  strokeDasharray="3 9"
                ></path>
                <circle cx="520" cy="320" r="9" fill="#fff"></circle>
                <circle
                  cx="560"
                  cy="400"
                  r="6"
                  fill="rgba(255,255,255,.7)"
                ></circle>
                <circle cx="660" cy="150" r="6" fill="#fff"></circle>
              </svg>
              <div className="final-in">
                <h2>{'Чтобы груз дошёл до каждого посёлка'}</h2>
                <p>
                  {
                    'Посмотрите, какие решения доступны, когда меняются условия доставки.'
                  }
                </p>
                <Link className="btn" to="/app" data-open-app="" viewTransition>
                  {'Открыть Northay '}
                  <span
                    className="arr"
                    style={{ background: 'var(--sky)' } as CSSProperties}
                  >
                    <svg className="i">
                      <use href="#i-arrow"></use>
                    </svg>
                  </span>
                </Link>
              </div>
            </div>
          </div>
        </section>
      </main>
      <footer className="lp-footer">
        <div className="wrap">
          <a
            className="wm"
            href="#top"
            style={{ fontSize: '22px' } as CSSProperties}
          >
            <span className="n">{'North'}</span>
            <span className="w">{'ay'}</span>
          </a>
          <nav aria-label="Нижняя навигация">
            <a href="#problem">{'Проблема'}</a>
            <a href="#how">{'Как работает'}</a>
            <a href="#features">{'Возможности'}</a>
            <Link to="/app" viewTransition>
              {'Открыть демо'}
            </Link>
          </nav>
          <span>
            {
              'Дизайн-прототип · кейс «Северный завоз» · МАИ, 2026. Данные демонстрационные, не часть ФГИС.'
            }
          </span>
        </div>
      </footer>
    </div>
  )
}
