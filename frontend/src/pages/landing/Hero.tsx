import { Icon } from '@/components/Icon'

export function Hero() {
  return (
    <section className="hero" id="top" aria-labelledby="heroTitle">
      <div className="hero-media">
        <img src="/images/northway-hero.jpg" alt="" fetchPriority="high" />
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
        />
        <circle cx="1080" cy="380" r="7" />
        <circle cx="905" cy="560" r="7" />
        <circle cx="812" cy="760" r="7" />
      </svg>
      <div className="hero-inner">
        <span className="eyebrow">
          Северный завоз · корректировка логистики
        </span>
        <h1 className="hero-title" id="heroTitle">
          <span className="ln">
            <span>Условия меняются.</span>
          </span>
          <span className="ln acc">
            <span>План поставок — тоже.</span>
          </span>
        </h1>
        <p className="hero-lead">
          Northway заранее показывает, какая поставка в северный посёлок может
          не успеть, и сравнивает варианты доставки по срокам, стоимости и
          ограничениям.
        </p>
        <div className="hero-cta">
          <a className="btn btn-primary" href="/app" data-open-app>
            Открыть Northway{' '}
            <span className="arr">
              <Icon name="arrow" />
            </span>
          </a>
          <a className="btn btn-glass" href="#how">
            Как это работает
          </a>
        </div>
        <div className="hero-facts" aria-label="Масштаб северного завоза">
          <span>
            <b className="tnum">2,9 тыс.</b>населённых пунктов
          </span>
          <span>
            <b className="tnum">2,1 млн</b>жителей
          </span>
          <span>
            <b className="tnum">≈ 4 млн т</b>грузов в год
            <small>Справка КРДВ, EastRussia</small>
          </span>
        </div>
      </div>
      <a className="hero-scroll" href="#problem">
        <i></i>Листайте
      </a>
    </section>
  )
}
