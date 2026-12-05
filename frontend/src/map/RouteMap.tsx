import { useEffect, useRef } from 'react'
import 'leaflet/dist/leaflet.css'
import { createMap, paint } from './paint'
import type { MapHandle, PaintOptions } from './paint'

interface Props {
  options: PaintOptions
  className?: string
  label?: string
  role?: string
  /** Подгонять границы только когда ключ изменился (иначе — при каждой отрисовке). */
  fitKey?: string
  onMap?: (map: MapHandle['map'] | null) => void
}

/**
 * Карта Leaflet. Режим (двигается/нет) задаётся при создании,
 * слои перерисовываются при каждом изменении options.
 */
export function RouteMap({
  options,
  className = 'lmap',
  label,
  role = 'img',
  fitKey,
  onMap,
}: Props) {
  const elRef = useRef<HTMLDivElement>(null)
  const handleRef = useRef<MapHandle | null>(null)
  const lastFit = useRef<string | null>(null)
  const optionsRef = useRef(options)
  const interactive = Boolean(options.interactive)

  useEffect(() => {
    if (!elRef.current) return
    const handle = createMap(elRef.current, interactive)
    handleRef.current = handle
    // новая карта ещё не знает своих границ, поэтому первая отрисовка должна подогнать вид
    lastFit.current = null
    onMap?.(handle.map)
    // размер контейнера может поменяться после первой отрисовки (шрифты, раскладка)
    const observer = new ResizeObserver(() => {
      handle.map.invalidateSize({ pan: false })
      if (!interactive) paint(handle, optionsRef.current)
    })
    observer.observe(elRef.current)
    return () => {
      observer.disconnect()
      onMap?.(null)
      handle.map.remove()
      handleRef.current = null
    }
    // карта создаётся один раз на элемент
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interactive])

  useEffect(() => {
    optionsRef.current = options
    const handle = handleRef.current
    if (!handle) return
    const refit = fitKey === undefined || fitKey !== lastFit.current
    paint(handle, {
      ...options,
      fit: refit ? options.fit : null,
      fly: Boolean(options.fly) && lastFit.current !== null,
    })
    if (fitKey !== undefined) lastFit.current = fitKey
  })

  return (
    <div ref={elRef} className={className} role={role} aria-label={label} />
  )
}
