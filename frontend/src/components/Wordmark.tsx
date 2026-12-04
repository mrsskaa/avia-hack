import type { CSSProperties } from 'react'

interface Props {
  href?: string
  label?: string
  style?: CSSProperties
}

/** Временный текстовый логотип до SVG-версии Northway. */
export function Wordmark({
  href = '#top',
  label = 'Northway — в начало',
  style,
}: Props) {
  return (
    <a className="wm" href={href} aria-label={label} style={style}>
      <span className="n">North</span>
      <span className="w">way</span>
    </a>
  )
}
