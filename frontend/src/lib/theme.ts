import { useCallback, useEffect, useState } from 'react'

export type Theme = 'light' | 'dark'
const KEY = 'nw-theme'

function initial(): Theme {
  try {
    const saved = localStorage.getItem(KEY)
    if (saved === 'light' || saved === 'dark') return saved
  } catch {
    /* хранилище недоступно */
  }
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches
    ? 'dark'
    : 'light'
}

function apply(theme: Theme) {
  document.documentElement.dataset.theme = theme
  try {
    localStorage.setItem(KEY, theme)
  } catch {
    /* хранилище недоступно */
  }
}

type VT = { startViewTransition?: (cb: () => void) => { ready: Promise<void> } }

/** Тема рабочего места: переключение с круговым раскрытием от кнопки. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initial)

  useEffect(() => apply(theme), [theme])

  const toggle = useCallback(
    (origin?: { x: number; y: number }) => {
      const next: Theme = theme === 'dark' ? 'light' : 'dark'
      const doc = document as Document & VT
      const reduce = window.matchMedia?.(
        '(prefers-reduced-motion: reduce)',
      ).matches
      if (!doc.startViewTransition || reduce || !origin) {
        apply(next)
        setTheme(next)
        return
      }
      const r = Math.hypot(
        Math.max(origin.x, window.innerWidth - origin.x),
        Math.max(origin.y, window.innerHeight - origin.y),
      )
      const t = doc.startViewTransition(() => {
        apply(next)
        setTheme(next)
      })
      t.ready.then(() => {
        document.documentElement.animate(
          {
            clipPath: [
              `circle(0px at ${origin.x}px ${origin.y}px)`,
              `circle(${r}px at ${origin.x}px ${origin.y}px)`,
            ],
          },
          {
            duration: 550,
            easing: 'cubic-bezier(0.65, 0, 0.35, 1)',
            pseudoElement: '::view-transition-new(root)',
          },
        )
      })
    },
    [theme],
  )

  return { theme, toggle }
}
