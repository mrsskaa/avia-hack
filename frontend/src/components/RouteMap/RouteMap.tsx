import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { NODES } from '@/data/demo'
import type { RouteMapProps } from './SchematicMap'
import { DEFAULT_LAYERS } from './layers'
import './geo-map.css'

const POINTS: Record<string, L.LatLngTuple> = {
  yakutsk: [62.03, 129.73],
  zhigansk: [66.77, 123.37],
  tiksi: [71.64, 128.87],
  nizhneyansk: [71.44, 136.07],
  ustkuyga: [70.01, 135.6],
  batagay: [67.65, 134.64],
  verkhoyansk: [67.55, 133.39],
  deputatsky: [69.3, 139.9],
}
const PATHS: Record<string, L.LatLngTuple[]> = {
  lena: [
    [62.03, 129.73],
    [63.92, 127.47],
    [65.8, 124],
    [66.77, 123.37],
    [68.9, 124.4],
    [70.68, 127.39],
    [71.64, 128.87],
  ],
  sea: [
    [71.64, 128.87],
    [72.05, 130.2],
    [72.1, 132.5],
    [71.85, 134.5],
    [71.44, 136.07],
  ],
  yana1: [
    [71.44, 136.07],
    [71, 136.15],
    [70.6, 135.8],
    [70.01, 135.6],
  ],
  yana1_lighter: [
    [71.44, 136.07],
    [71.05, 136.6],
    [70.6, 136.4],
    [70.01, 135.6],
  ],
  yana2: [
    [70.01, 135.6],
    [69.4, 135.25],
    [68.8, 135],
    [67.65, 134.64],
  ],
  yana3: [
    [67.65, 134.64],
    [67.62, 134],
    [67.55, 133.39],
  ],
  wr_dep: [
    [70.01, 135.6],
    [69.8, 137.2],
    [69.5, 138.6],
    [69.3, 139.9],
  ],
  wr_bat: [
    [62.03, 129.73],
    [64.4, 133.2],
    [65.7, 134.2],
    [67.65, 134.64],
  ],
  air_bat: [
    [62.03, 129.73],
    [64.9, 131.2],
    [67.65, 134.64],
  ],
}

export function RouteMap({
  shipments,
  selectedId,
  variantSegments,
  layers = DEFAULT_LAYERS,
  onSelect,
  ariaLabel,
  className,
  transitionName,
  problemState,
}: RouteMapProps) {
  const element = useRef<HTMLDivElement>(null)
  const instance = useRef<L.Map | null>(null)
  const interactive = !!onSelect
  useEffect(() => {
    if (!element.current) return
    const map = L.map(element.current, {
      zoomControl: interactive,
      scrollWheelZoom: interactive,
      dragging: interactive,
      touchZoom: interactive,
      doubleClickZoom: interactive,
      keyboard: interactive,
      attributionControl: true,
    }).setView([68.3, 132], 4)
    instance.current = map
    map.attributionControl.setPrefix(false)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 12,
      attribution: '© OpenStreetMap contributors',
    }).addTo(map)
    const observer = new ResizeObserver(() => map.invalidateSize())
    observer.observe(element.current)
    return () => {
      observer.disconnect()
      map.remove()
      instance.current = null
    }
  }, [interactive])

  useEffect(() => {
    const map = instance.current
    if (!map) return
    const group = L.layerGroup().addTo(map)
    const selected = shipments.find((s) => s.id === selectedId)
    const line = (
      id: string,
      color: string,
      weight: number,
      dashArray?: string,
    ) => {
      if (PATHS[id])
        L.polyline(PATHS[id], {
          color,
          weight,
          dashArray,
          opacity: 0.9,
          interactive: false,
        }).addTo(group)
    }
    if (layers.winter)
      ['wr_dep', 'wr_bat'].forEach((id) => line(id, '#9aa7b8', 2, '3 8'))
    if (layers.routes)
      [...new Set(shipments.flatMap((s) => s.segments))].forEach((id) =>
        line(id, '#71b9d9', 3, id === 'air_bat' ? '6 8' : undefined),
      )
    selected?.segments.forEach((id) =>
      line(id, variantSegments ? '#87c8e5' : '#00b4fb', 5),
    )
    variantSegments?.forEach((id) => line(id, '#139d75', 5, '10 8'))
    if (
      layers.problems &&
      problemState !== 'none' &&
      selected?.problemSegmentId
    )
      line(selected.problemSegmentId, '#e5484d', 6, '8 8')
    NODES.forEach((node) => {
      const ll = POINTS[node.id]
      if (!ll) return
      const active = selected?.destinationId === node.id
      const marker = L.circleMarker(ll, {
        radius: active ? 8 : 5,
        color: '#fff',
        weight: 2,
        fillColor: active ? '#00b4fb' : '#506c80',
        fillOpacity: 1,
      }).addTo(group)
      if (layers.labels)
        marker.bindTooltip(node.name, {
          permanent: true,
          direction: 'right',
          className: 'northay-map-label',
          offset: [9, 0],
        })
    })
    shipments.forEach((s) => {
      const ll =
        (
          {
            'NH-014': [71.64, 128.87],
            'NH-011': [72.05, 131.6],
            'NH-021': [70.01, 135.6],
            'NH-007': [68.8, 135],
          } as Record<string, L.LatLngTuple>
        )[s.id] ?? POINTS[s.destinationId]
      if (!ll) return
      const color =
        s.status === 'risk'
          ? '#f5a524'
          : s.status === 'delayed'
            ? '#e5484d'
            : '#00b4fb'
      const marker = L.circleMarker(ll, {
        radius: s.id === selectedId ? 12 : 7,
        fillColor: color,
        fillOpacity: 1,
        color: '#fff',
        weight: 3,
      }).addTo(group)
      marker.bindTooltip(`${s.id} · ${s.cargo}`)
      if (onSelect) marker.on('click', () => onSelect(s.id))
    })
    const paths = selected
      ? selected.segments.flatMap((id) => PATHS[id] ?? [])
      : Object.values(POINTS)
    if (paths.length) {
      const narrow = innerWidth < 860
      const options: L.FitBoundsOptions = interactive
        ? {
            paddingTopLeft: narrow ? [20, 30] : [320, 40],
            paddingBottomRight: narrow ? [20, 200] : [selected ? 420 : 30, 50],
            animate: false,
            maxZoom: 7,
          }
        : { padding: [30, 30], animate: false, maxZoom: 6 }
      map.fitBounds(L.latLngBounds(paths), options)
    }
    return () => {
      group.remove()
    }
  }, [
    shipments,
    selectedId,
    variantSegments,
    layers,
    onSelect,
    interactive,
    problemState,
  ])
  return (
    <div
      ref={element}
      role="region"
      aria-label={ariaLabel}
      className={`geo-map ${interactive ? 'interactive' : ''} ${className ?? ''}`}
      style={
        transitionName ? { viewTransitionName: transitionName } : undefined
      }
    />
  )
}
