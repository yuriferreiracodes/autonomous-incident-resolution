// These types mirror backend/app/schemas.py
export type IncidentStatus =
  | 'open'
  | 'analyzing'
  | 'awaiting_approval'
  | 'creating_issue'
  | 'approved'
  | 'rejected'
  | 'failed'
  | 'resolved'

export interface Incident {
  id: number
  source: 'app' | 'webhook'
  title: string
  message: string
  status: IncidentStatus
  occurrences: number
  first_seen: string
  last_seen: string
  evidence: {
    traceback: string | null
    location: string | null
    source_code: string | null
    logs: { level: string; message: string }[]
    alert: Record<string, unknown> | null
  }
  analysis: {
    summary: string
    root_cause: string
    fix_plan: string[]
    confidence: 'low' | 'medium' | 'high'
  } | null
  analyzed_by: string | null
  issue_draft: { title: string; body: string } | null
  issue_url: string | null
  error: string | null
}

export interface AppConfig {
  analyzer: string
  github_repository: string | null
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly body: { incident_id?: number | null } | null,
  ) {
    super(message)
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, options)
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = body?.detail
    throw new ApiError(
      typeof detail === 'string' ? detail : `The API answered with ${response.status}`,
      body,
    )
  }
  return body
}

function post<T>(path: string, data?: object): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    ...(data && {
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),
  })
}

export const getConfig = () => request<AppConfig>('/config')
export const listIncidents = () => request<Incident[]>('/incidents')
export const analyze = (id: number) => post<Incident>(`/incidents/${id}/analyze`)
export const decide = (id: number, approved: boolean) =>
  post<Incident>(`/incidents/${id}/decision`, { approved })
export const resolve = (id: number) => post<Incident>(`/incidents/${id}/resolve`)

// These endpoints always fail. The 500 response has the ID of the incident.
export async function triggerError(name: string): Promise<number | null> {
  try {
    await post(`/errors/${name}`)
  } catch (error) {
    if (error instanceof ApiError && error.body?.incident_id) return error.body.incident_id
    throw error
  }
  return null
}

export interface Product {
  id: number
  name: string
  price: number
}

export interface Order {
  product_id: number
  customer: 'member' | 'guest'
  payment: 'card' | 'gift_card'
}

export const listProducts = () => request<Product[]>('/shop/products')
export const getRating = (id: number) =>
  request<{ average: number; count: number }>(`/shop/products/${id}/rating`)
export const createOrder = (order: Order) =>
  post<{ product: string; total: number; sent_to: string }>('/shop/orders', order)
