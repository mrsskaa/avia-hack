import { useEffect, type RefObject } from 'react'

export function useLandingMotion(ref: RefObject<HTMLDivElement | null>) {
  useEffect(() => {
    const root = ref.current
    if (!root) return
    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries)
          if (entry.isIntersecting) {
            entry.target.classList.add('in')
            observer.unobserve(entry.target)
          }
      },
      { threshold: 0.15 },
    )
    root
      .querySelectorAll('[data-rv], #season, #steps, .bars')
      .forEach((el) => observer.observe(el))
    let frame = 0
    const update = () => {
      frame = 0
      root
        .querySelector('#lpHeader')
        ?.classList.toggle('solid', scrollY > innerHeight * 0.75)
      if (motion.matches) return
      root
        .querySelector<HTMLElement>('#top')
        ?.style.setProperty(
          '--p',
          String(Math.min(scrollY / (innerHeight * 0.95), 1)),
        )
      const preview = root.querySelector<HTMLElement>('#pvStage')
      if (preview)
        preview.style.setProperty(
          '--q',
          String(
            Math.max(
              0,
              Math.min(
                (innerHeight - preview.getBoundingClientRect().top) /
                  (innerHeight * 0.85),
                1,
              ),
            ),
          ),
        )
    }
    const scroll = () => {
      if (!frame) frame = requestAnimationFrame(update)
    }
    update()
    window.addEventListener('scroll', scroll, { passive: true })
    return () => {
      observer.disconnect()
      window.removeEventListener('scroll', scroll)
      cancelAnimationFrame(frame)
    }
  }, [ref])
}
