import type {
  ApiAssistantAnswer,
  ApiAssistantMessage,
  ApiCalculation,
  ApiForecast,
  ApiNetwork,
  ApiScenario,
  ApiShipment,
  ApiShipmentDetail,
  ApiShipmentForecast,
} from './types'

/** Базовый адрес API. В dev запросы /api проксирует Vite; для другого сервера задайте VITE_API_BASE_URL. */
const BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

export class ApiError extends Error {
  status: number
  code: string
  constructor(status: number, code: string, message: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

async function request<T>(
  path: string,
  init: RequestInit & { signal?: AbortSignal } = {},
): Promise<T> {
  let res: Response
  try {
    res = await fetch(BASE + path, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(init.headers ?? {}) },
    })
  } catch (e) {
    if ((e as Error).name === 'AbortError') throw e
    throw new ApiError(0, 'network', 'нет соединения с API')
  }
  if (res.status === 204) return undefined as T
  const body = (await res.json().catch(() => null)) as
    { code?: string; message?: string } | T | null
  if (!res.ok) {
    const err = (body ?? {}) as { code?: string; message?: string }
    throw new ApiError(
      res.status,
      err.code ?? `http_${res.status}`,
      err.message ?? `Ошибка API ${res.status}`,
    )
  }
  return body as T
}

const q = (params: Record<string, string>) =>
  '?' + new URLSearchParams(params).toString()

export const api = {
  network: (corridorId: string, signal?: AbortSignal) =>
    request<ApiNetwork>(`/api/v1/corridors/${corridorId}/network`, { signal }),
  shipments: (corridorId: string, asOf: string, signal?: AbortSignal) =>
    request<ApiShipment[]>(
      '/api/v1/shipments' + q({ corridor_id: corridorId, as_of: asOf }),
      { signal },
    ),
  shipment: (id: string, asOf: string, signal?: AbortSignal) =>
    request<ApiShipmentDetail>(`/api/v1/shipments/${id}` + q({ as_of: asOf }), {
      signal,
    }),
  shipmentForecast: (id: string, asOf: string, signal?: AbortSignal) =>
    request<ApiShipmentForecast>(
      `/api/v1/shipments/${id}/forecast` + q({ as_of: asOf }),
      { signal },
    ),
  forecast: (
    corridorId: string,
    segmentId: string,
    asOf: string,
    signal?: AbortSignal,
  ) =>
    request<ApiForecast>(
      '/api/v1/forecasts' +
        q({ corridor_id: corridorId, segment_id: segmentId, as_of: asOf }),
      { signal },
    ),
  calculate: (shipmentId: string, asOf: string, signal?: AbortSignal) =>
    request<ApiCalculation>('/api/v1/calculations', {
      method: 'POST',
      body: JSON.stringify({ shipment_id: shipmentId, as_of: asOf }),
      signal,
    }),
  calculation: (id: string, signal?: AbortSignal) =>
    request<ApiCalculation>(`/api/v1/calculations/${id}`, { signal }),
  askAssistant: (
    input: {
      shipment_id: string
      question: string
      calculation_id: string | null
      history: ApiAssistantMessage[]
    },
    asOf: string,
    variantId?: string,
    signal?: AbortSignal,
  ) =>
    request<ApiAssistantAnswer>(
      '/api/v1/assistant/ask' +
        q({ as_of: asOf, ...(variantId ? { variant_id: variantId } : {}) }),
      { method: 'POST', body: JSON.stringify(input), signal },
    ),
  scenarios: (signal?: AbortSignal) =>
    request<ApiScenario[]>('/api/v1/scenarios', { signal }),
  saveScenario: (calculationId: string, variantId: string) =>
    request<ApiScenario>('/api/v1/scenarios', {
      method: 'POST',
      body: JSON.stringify({
        calculation_id: calculationId,
        variant_id: variantId,
      }),
    }),
  deleteScenario: (id: string) =>
    request<void>(`/api/v1/scenarios/${id}`, { method: 'DELETE' }),
}
