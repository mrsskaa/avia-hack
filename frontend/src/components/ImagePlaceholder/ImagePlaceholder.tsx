import styles from './ImagePlaceholder.module.css'

type Scene = 'river' | 'shoal' | 'village'

interface ImagePlaceholderProps {
  assetId: string
  scene: Scene
  /** Что за изображение нужно — подпись для дизайнера */
  brief: string
  className?: string
  /** Где разместить подпись */
  captionPosition?: 'bottom-left' | 'bottom-right' | 'top-right'
}

/**
 * Спроектированный плейсхолдер: условная иллюстрация в пропорциях будущей
 * фотографии и подпись с описанием нужного кадра. Заменяется фото по ID
 * из Northay_visual_assets.md.
 */
export function ImagePlaceholder({
  assetId,
  scene,
  brief,
  className,
  captionPosition = 'bottom-left',
}: ImagePlaceholderProps) {
  return (
    <div className={`${styles.frame} ${className ?? ''}`}>
      <svg
        className={styles.art}
        viewBox="0 0 1200 700"
        preserveAspectRatio="xMidYMid slice"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id={`sky-${assetId}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#dff4fe" />
            <stop offset="0.55" stopColor="#f3fbff" />
            <stop offset="1" stopColor="#ffffff" />
          </linearGradient>
          <linearGradient id={`water-${assetId}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#a9def7" />
            <stop offset="1" stopColor="#6cc6ef" />
          </linearGradient>
        </defs>
        <rect width="1200" height="700" fill={`url(#sky-${assetId})`} />
        {/* Дальние сопки */}
        <path
          d="M0 300 C 140 230, 260 260, 380 238 C 520 210, 640 270, 780 240 C 920 210, 1040 250, 1200 228 V 360 H 0 Z"
          fill="#cfe3ee"
        />
        <path
          d="M0 340 C 180 300, 300 320, 470 300 C 650 280, 760 330, 960 300 C 1060 286, 1140 300, 1200 296 V 400 H 0 Z"
          fill="#b9d4e2"
        />
        {/* Берега */}
        <path d="M0 360 H1200 V700 H0 Z" fill="#9fb9a6" opacity="0.55" />
        {/* Река */}
        <path
          d="M420 360 C 520 360, 720 360, 800 360 C 980 470, 1120 560, 1200 600 V700 H0 V640 C 160 560, 320 450, 420 360 Z"
          fill={`url(#water-${assetId})`}
        />
        <g
          stroke="#ffffff"
          strokeOpacity="0.55"
          strokeWidth="3"
          strokeLinecap="round"
        >
          <path d="M520 420 h90" />
          <path d="M380 520 h140" />
          <path d="M720 470 h120" />
          <path d="M240 620 h180" />
          <path d="M820 600 h160" />
        </g>

        {scene === 'shoal' && (
          <g>
            <path
              d="M560 520 C 640 492, 780 500, 860 528 C 820 548, 660 556, 560 520 Z"
              fill="#e7d9b8"
            />
            <path
              d="M600 520 C 660 506, 760 508, 820 524"
              stroke="#cdb98d"
              strokeWidth="3"
              fill="none"
            />
            <g transform="translate(380 548)">
              <path d="M0 0 h170 l-18 26 h-140 z" fill="#2b2d30" />
              <rect
                x="110"
                y="-34"
                width="42"
                height="34"
                rx="4"
                fill="#f5f7fa"
              />
              <rect x="16" y="-14" width="84" height="14" fill="#6e7889" />
            </g>
            <g fontFamily="Onest, sans-serif" fontSize="22" fill="#9a5b00">
              <path d="M880 470 v70" stroke="#f0a020" strokeWidth="4" />
              <path d="M880 470 h26 v18 h-26" fill="#f0a020" />
            </g>
          </g>
        )}

        {scene === 'river' && (
          <g>
            <g transform="translate(640 520)">
              <path d="M0 0 h300 l-30 40 h-250 z" fill="#2b2d30" />
              <rect
                x="20"
                y="-26"
                width="200"
                height="26"
                rx="3"
                fill="#35373a"
              />
              <rect
                x="30"
                y="-46"
                width="60"
                height="20"
                rx="3"
                fill="#00b4fb"
              />
              <rect
                x="96"
                y="-46"
                width="60"
                height="20"
                rx="3"
                fill="#1eaff7"
              />
              <rect
                x="232"
                y="-62"
                width="52"
                height="62"
                rx="5"
                fill="#f5f7fa"
              />
              <rect
                x="240"
                y="-54"
                width="36"
                height="12"
                rx="2"
                fill="#9fd9f5"
              />
            </g>
            <path
              d="M640 562 C 560 580, 460 600, 360 640"
              stroke="#ffffff"
              strokeOpacity="0.7"
              strokeWidth="4"
              fill="none"
            />
            {/* Береговая инфраструктура */}
            <g transform="translate(1000 330)">
              <rect x="0" y="0" width="44" height="40" rx="6" fill="#e9eef3" />
              <rect x="54" y="8" width="44" height="32" rx="6" fill="#dfe6ec" />
              <rect x="108" y="-6" width="10" height="46" fill="#6e7889" />
            </g>
          </g>
        )}

        {scene === 'village' && (
          <g>
            <g
              transform="translate(560 300)"
              fill="#f5f7fa"
              stroke="#9fb0bf"
              strokeWidth="2"
            >
              {[0, 90, 170, 260, 340, 430].map((dx, i) => (
                <g key={dx} transform={`translate(${dx} ${i % 2 ? 14 : 0})`}>
                  <rect x="0" y="20" width="62" height="40" />
                  <path
                    d="M-6 22 L31 0 L68 22 Z"
                    fill={i % 3 ? '#cfe3ee' : '#00b4fb'}
                  />
                </g>
              ))}
            </g>
            <g transform="translate(1040 352)">
              <rect x="0" y="0" width="160" height="10" fill="#6e7889" />
              {[10, 50, 90, 130].map((dx) => (
                <rect
                  key={dx}
                  x={dx}
                  y="10"
                  width="6"
                  height="26"
                  fill="#6e7889"
                />
              ))}
            </g>
            <g transform="translate(440 300)">
              <rect
                x="0"
                y="22"
                width="40"
                height="38"
                rx="18"
                fill="#e9eef3"
              />
              <rect
                x="50"
                y="22"
                width="40"
                height="38"
                rx="18"
                fill="#e9eef3"
              />
            </g>
          </g>
        )}
      </svg>
      <span className={`${styles.caption} ${styles[captionPosition]}`}>
        <strong>{assetId}</strong> · {brief}
      </span>
    </div>
  )
}
