import type { SVGProps } from 'react'

const PATHS = {
  ship: 'M3 17l2 3h14l2-3M5 17V11l7-3 7 3v6M12 4v4M9 6h6',
  plane:
    'M10.5 3.5l2 0 1 6 6 3v2l-6-1.5-.5 4 2 1.5v1.5l-3.5-1-3.5 1V18.5l2-1.5-.5-4L3.5 14.5v-2l6-3z',
  truck:
    'M3 6h11v10H3zM14 10h4l3 3v3h-7M7 19a2 2 0 100-4 2 2 0 000 4zM17 19a2 2 0 100-4 2 2 0 000 4z',
  lighter: 'M2 15h20l-2 4H4zM6 15v-4h12v4M9 11V8h6v3',
  alert: 'M12 3l10 18H2zM12 10v5M12 18h.01',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  clock: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2',
  search: 'M11 19a8 8 0 100-16 8 8 0 000 16zM21 21l-4.3-4.3',
  filter: 'M4 5h16l-6 8v5l-4 2v-7z',
  layers: 'M12 3l9 5-9 5-9-5zM3 13l9 5 9-5',
  chevronDown: 'M6 9l6 6 6-6',
  chevronRight: 'M9 6l6 6-6 6',
  close: 'M6 6l12 12M18 6L6 18',
  map: 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14',
  table: 'M3 5h18v14H3zM3 10h18M3 15h18M9 5v14',
  save: 'M5 3h11l3 3v15H5zM8 3v6h8V3M8 21v-7h8v7',
  arrowRight: 'M5 12h14M13 6l6 6-6 6',
  arrowLeft: 'M19 12H5M11 6l-6 6 6 6',
  drop: 'M12 3s6 6.5 6 11a6 6 0 01-12 0c0-4.5 6-11 6-11z',
  snow: 'M12 2v20M4.9 6.5l14.2 11M19.1 6.5L4.9 17.5',
  info: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 11v6M12 7.5h.01',
  scenario: 'M4 6h6v4H4zM14 14h6v4h-6zM7 10v4a2 2 0 002 2h5',
  refresh: 'M20 11a8 8 0 10-2.3 5.7M20 4v7h-7',
  pin: 'M12 22s7-6.5 7-12a7 7 0 10-14 0c0 5.5 7 12 7 12zM12 12.5a2.5 2.5 0 100-5 2.5 2.5 0 000 5z',
  menu: 'M4 7h16M4 12h16M4 17h16',
  calendar: 'M4 5h16v16H4zM4 10h16M8 3v4M16 3v4',
  cloudOff:
    'M3 3l18 18M7 18h10a4 4 0 001.6-7.7A6 6 0 008 7.2M5.3 9.6A4.5 4.5 0 007 18',
} as const

export type IconName = keyof typeof PATHS

interface IconProps extends SVGProps<SVGSVGElement> {
  name: IconName
  size?: number
}

export function Icon({ name, size = 20, ...rest }: IconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...rest}
    >
      <path d={PATHS[name]} />
    </svg>
  )
}
