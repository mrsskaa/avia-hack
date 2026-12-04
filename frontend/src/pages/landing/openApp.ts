/**
 * Переход на рабочее место: превью (или кнопка) раскрывается на весь экран.
 * Без анимации на узких экранах и при prefers-reduced-motion.
 */
export function openAppWithMorph(source: HTMLElement, go: () => void) {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (reduced || window.innerWidth < 860) {
    go()
    return
  }
  const frame = document.getElementById('pvFrame')
  const fr = frame?.getBoundingClientRect()
  const src =
    frame && fr && fr.top < window.innerHeight && fr.bottom > 0 ? frame : source
  const r = src.getBoundingClientRect()
  const morph = document.createElement('div')
  morph.className = 'morph'
  Object.assign(morph.style, {
    left: r.left + 'px',
    top: r.top + 'px',
    width: r.width + 'px',
    height: r.height + 'px',
  })
  document.body.appendChild(morph)
  requestAnimationFrame(() =>
    requestAnimationFrame(() =>
      Object.assign(morph.style, {
        left: '0px',
        top: '0px',
        width: window.innerWidth + 'px',
        height: window.innerHeight + 'px',
        borderRadius: '0px',
      }),
    ),
  )
  window.setTimeout(() => {
    go()
    window.setTimeout(() => {
      morph.style.opacity = '0'
      window.setTimeout(() => morph.remove(), 400)
    }, 80)
  }, 600)
}
