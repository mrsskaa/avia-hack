import type { ReactNode } from 'react'

export type IconName =
  | 'arrow'
  | 'right'
  | 'left'
  | 'ship'
  | 'ice'
  | 'truck'
  | 'plane'
  | 'crane'
  | 'drop'
  | 'alert'
  | 'clock'
  | 'split'
  | 'map'
  | 'table'
  | 'flask'
  | 'search'
  | 'x'
  | 'check'
  | 'save'
  | 'plus'
  | 'minus'
  | 'target'
  | 'layers'
  | 'cloud'
  | 'cal'
  | 'info'
  | 'box'
  | 'med'
  | 'filter'
  | 'pin'
  | 'sun'
  | 'moon'
  | 'agent'
  | 'send'

const SHAPES: Record<IconName, ReactNode> = {
  arrow: (
    <>
      <path d="M7 17L17 7M8 7h9v9" />
    </>
  ),
  right: (
    <>
      <path d="M5 12h14M13 6l6 6-6 6" />
    </>
  ),
  left: (
    <>
      <path d="M19 12H5M11 6l-6 6 6 6" />
    </>
  ),
  ship: (
    <>
      <path d="M3 17l2 3h14l2-3M5 17v-6l7-3 7 3v6M12 4v4M9 6h6" />
    </>
  ),
  ice: (
    <>
      <path d="M12 2v20M4 7l16 10M20 7L4 17M9 3l3 3 3-3M9 21l3-3 3 3" />
    </>
  ),
  truck: (
    <>
      <path d="M3 6h11v10H3zM14 10h4l3 3v3h-7" />
      <circle cx="7" cy="18" r="2" />
      <circle cx="17" cy="18" r="2" />
    </>
  ),
  plane: (
    <>
      <path d="M10.5 3.5h2l1 6 6 3v2l-6-1.5-.5 4 2 1.5v1.5l-3.5-1-3.5 1v-1.5l2-1.5-.5-4-6 1.5v-2l6-3z" />
    </>
  ),
  crane: (
    <>
      <path d="M4 21V5l14-2v4M4 5h17M18 7v5M16 12h4v3h-4zM2 21h8" />
    </>
  ),
  drop: (
    <>
      <path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z" />
    </>
  ),
  alert: (
    <>
      <path d="M12 3l10 18H2zM12 10v5M12 18h.01" />
    </>
  ),
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  split: (
    <>
      <path d="M6 3v6a6 6 0 0 0 6 6h6M18 3v12M15 18l3 3 3-3" />
    </>
  ),
  map: (
    <>
      <path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14" />
    </>
  ),
  table: (
    <>
      <path d="M3 5h18v14H3zM3 10h18M3 15h18M9 5v14" />
    </>
  ),
  flask: (
    <>
      <path d="M9 3h6M10 3v6L4 19a1.5 1.5 0 0 0 1.3 2h13.4a1.5 1.5 0 0 0 1.3-2L14 9V3M7 14h10" />
    </>
  ),
  search: (
    <>
      <circle cx="11" cy="11" r="8" />
      <path d="M21 21l-4.3-4.3" />
    </>
  ),
  x: (
    <>
      <path d="M6 6l12 12M18 6L6 18" />
    </>
  ),
  check: (
    <>
      <path d="M5 12.5l4.5 4.5L19 7.5" />
    </>
  ),
  save: (
    <>
      <path d="M5 3h11l3 3v15H5zM8 3v6h8V3M8 21v-7h8v7" />
    </>
  ),
  plus: (
    <>
      <path d="M12 5v14M5 12h14" />
    </>
  ),
  minus: (
    <>
      <path d="M5 12h14" />
    </>
  ),
  target: (
    <>
      <circle cx="12" cy="12" r="8" />
      <circle cx="12" cy="12" r="3" />
      <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
    </>
  ),
  layers: (
    <>
      <path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5" />
    </>
  ),
  cloud: (
    <>
      <path d="M3 3l18 18M7 18h10a4 4 0 0 0 1.6-7.7A6 6 0 0 0 8 7.2M5.3 9.6A4.5 4.5 0 0 0 7 18" />
    </>
  ),
  cal: (
    <>
      <path d="M4 5h16v16H4zM4 10h16M8 3v4M16 3v4" />
    </>
  ),
  info: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v6M12 7.5h.01" />
    </>
  ),
  box: (
    <>
      <path d="M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10" />
    </>
  ),
  med: (
    <>
      <rect x="4" y="4" width="16" height="16" rx="4" />
      <path d="M12 8v8M8 12h8" />
    </>
  ),
  filter: (
    <>
      <path d="M4 5h16l-6 8v5l-4 2v-7z" />
    </>
  ),
  pin: (
    <>
      <path d="M12 22s7-6.5 7-12a7 7 0 1 0-14 0c0 5.5 7 12 7 12z" />
      <circle cx="12" cy="10" r="2.5" />
    </>
  ),
  sun: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </>
  ),
  moon: (
    <>
      <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />
    </>
  ),
  agent: (
    <>
      <path d="M12 3l1.6 4.4L18 9l-4.4 1.6L12 15l-1.6-4.4L6 9l4.4-1.6z" />
      <path d="M18.5 14.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z" />
      <path d="M5.5 15.5l.6 1.4 1.4.6-1.4.6-.6 1.4-.6-1.4-1.4-.6 1.4-.6z" />
    </>
  ),
  send: (
    <>
      <path d="M4 12l16-8-6 16-2.5-6.5z" />
    </>
  ),
}

/** Спрайт иконок: один раз в корне, остальные места ссылаются через <use>. */
export function IconSprite() {
  return (
    <svg
      width="0"
      height="0"
      style={{ position: 'absolute' }}
      aria-hidden="true"
    >
      <defs>
        {(Object.keys(SHAPES) as IconName[]).map((name) => (
          <symbol key={name} id={`i-${name}`} viewBox="0 0 24 24">
            {SHAPES[name]}
          </symbol>
        ))}
      </defs>
    </svg>
  )
}

export function Icon({ name }: { name: IconName }) {
  return (
    <svg className="i" aria-hidden="true">
      <use href={`#i-${name}`} />
    </svg>
  )
}
