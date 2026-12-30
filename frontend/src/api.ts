import { useQuery } from '@tanstack/react-query'
import type { components } from './openapi'

export type Identity = components['schemas']['Identity']
export type Bracket = components['schemas']['Bracket']
export type Results = components['schemas']['Results']
export type Platform = components['schemas']['Platform']
export type Token = components['schemas']['Session']
export type Row = Record<string, unknown>
export type Page<T> = { items: T[]; nextCursor: number | null }
export type Tournament = {
  tournament_id: number; title_id: number; organiser_id: number; name: string; status: string
  start_at: string; deadline: string; format: string; entry_type: string; modality: string; platform: string | null
  venue_id: number | null; ticket_capacity: number | null; capacity: number; roster_size: number; fee_paisa: number
}
export type Title = { title_id: number; name: string; publisher?: string }
export type Featured = Pick<Tournament,'tournament_id'|'name'|'status'|'start_at'|'fee_paisa'>
export type CatalogEntry = {
  id: string; title: string; purpose: string; source: 'Oracle'|'MongoDB'; concept: string
  screen: string; parameters: Record<string, string | number>; statement: unknown
}

export class ApiError extends Error {
  constructor(message: string, public status: number, public requestId?: string) { super(message) }
}

export async function api<T>(path: string, options: { token?: string; method?: string; body?: unknown; signal?: AbortSignal } = {}): Promise<T> {
  const headers = new Headers({ Accept: 'application/json' })
  if (options.body !== undefined) headers.set('Content-Type', 'application/json')
  if (options.token) headers.set('Authorization', `Bearer ${options.token}`)
  const res = await fetch(`/api/v1${path}`, {
    headers, method: options.method, signal: options.signal,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  })
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && options.token) window.dispatchEvent(new Event('arenax-session-expired'))
    throw new ApiError(data?.error?.message || 'ArenaX could not complete the request.', res.status, data?.error?.requestId)
  }
  if (data === null) throw new ApiError('The API returned an unreadable response.', 502)
  return data as T
}

export const resource = (path: string, params: Record<string, string | number | undefined>) => {
  const query = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => { if (value !== undefined && value !== '') query.set(key, String(value)) })
  return query.size ? `${path}?${query}` : path
}

export function useApi<T>(path: string, token?: string, enabled = true) {
  return useQuery({ queryKey: [token ? 'private' : 'public', path], enabled,
    queryFn: ({ signal }) => api<T>(path, { token, signal }),
    retry: (count, error) => count < 1 && (!(error instanceof ApiError) || error.status >= 500),
  })
}

export const money = (paisa: number) => new Intl.NumberFormat('en-PK', { currency: 'PKR', style: 'currency', maximumFractionDigits: paisa % 100 === 0 ? 0 : 2 }).format(paisa / 100)
export const date = (value: string) => new Intl.DateTimeFormat('en-PK', { dateStyle: 'medium' }).format(new Date(value))
export const pretty = (value: string) => value.replaceAll('_', ' ').toLowerCase().replace(/\b\w/g, a => a.toUpperCase())
