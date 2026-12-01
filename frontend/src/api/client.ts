import type { ProblemDetails } from '../types/api'

export class ApiError extends Error {
  readonly status: number
  constructor(status: number, problem: ProblemDetails) {
    super(problem.detail ?? problem.title ?? 'Erro ao comunicar com o servidor.')
    this.status = status
  }
}

export const apiBaseUrl = () => (import.meta.env.VITE_API_BASE_URL ?? '/api/v1').replace(/\/$/, '')

type ApiOptions = {
  method?: string
  token?: string | null
  body?: unknown
}

export async function apiRequest<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const headers = new Headers()
  headers.set('Accept', 'application/json')
  if (options.body !== undefined) headers.set('Content-Type', 'application/json')
  if (options.token) headers.set('Authorization', `Bearer ${options.token}`)

  const res = await fetch(`${apiBaseUrl()}${path}`, {
    method: options.method,
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  })

  if (!res.ok) {
    let problem: ProblemDetails = { status: res.status }
    try {
      problem = (await res.json()) as ProblemDetails
    } catch {
      /* fallback */
    }
    throw new ApiError(res.status, problem)
  }
  if (res.status === 204 || res.headers.get('content-length') === '0') {
    return undefined as T
  }
  return (await res.json()) as T
}