export interface MapLayers {
  routes: boolean
  problems: boolean
  winter: boolean
  labels: boolean
}

export const DEFAULT_LAYERS: MapLayers = {
  routes: true,
  problems: true,
  winter: true,
  labels: true,
}
