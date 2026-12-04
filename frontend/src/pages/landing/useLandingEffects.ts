import { useEffect } from 'react'

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v))

/** Появление блоков при скролле, параллакс героя и наклон превью. */
export function useLandingEffects() {
  useEffect(() => {
    document.title = 'Northway — северный завоз без срывов'
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')

    const io = new IntersectionObserver(
      (entries) =>
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('in')
            io.unobserve(entry.target)
          }
        }),
      { threshold: 0.2, rootMargin: '0px 0px -6% 0px' },
    )
    document
      .querySelectorAll('[data-rv], #season, #steps, .bars')
      .forEach((el) => io.observe(el))

    const hero = document.getElementById('top')
    const header = document.getElementById('lpHeader')
    const stage = document.getElementById('pvStage')
    let ticking = false
    const onScroll = () => {
      ticking = false
      const y = window.scrollY
      const vh = window.innerHeight
      header?.classList.toggle('solid', y > vh * 0.75)
      if (!reduced.matches) {
        hero?.style.setProperty('--p', clamp(y / (vh * 0.95), 0, 1).toFixed(3))
        if (stage) {
          const r = stage.getBoundingClientRect()
          stage.style.setProperty(
            '--q',
            clamp((vh - r.top) / (vh * 0.85), 0, 1).toFixed(3),
          )
        }
      }
    }
    const onScrollEvent = () => {
      if (!ticking) {
        ticking = true
        requestAnimationFrame(onScroll)
      }
    }
    window.addEventListener('scroll', onScrollEvent, { passive: true })
    onScroll()
    const raf = requestAnimationFrame(() =>
      document.body.classList.add('ready'),
    )

    return () => {
      io.disconnect()
      cancelAnimationFrame(raf)
      window.removeEventListener('scroll', onScrollEvent)
      document.body.classList.remove('ready')
    }
  }, [])
}
