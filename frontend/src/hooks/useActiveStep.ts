import { useEffect, useState, type RefObject } from 'react'

/**
 * Возвращает индекс шага, который сейчас ближе всего к центру экрана.
 * Шаги ищутся по атрибуту data-step внутри контейнера.
 */
export function useActiveStep(rootRef: RefObject<HTMLElement | null>) {
  const [active, setActive] = useState(0)

  useEffect(() => {
    const root = rootRef.current
    if (!root || !('IntersectionObserver' in window)) return
    const steps = Array.from(root.querySelectorAll<HTMLElement>('[data-step]'))
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setActive(Number((entry.target as HTMLElement).dataset.step))
          }
        })
      },
      { rootMargin: '-45% 0px -45% 0px', threshold: 0 },
    )
    steps.forEach((s) => observer.observe(s))
    return () => observer.disconnect()
  }, [rootRef])

  return active
}
