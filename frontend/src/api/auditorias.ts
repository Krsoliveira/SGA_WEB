import { apiRequest } from './client'
import type { AuditoriaResumo, DashboardResumo, PaginaResponse, StatusAuditoria } from '../types/api'

export const fetchDashboardResumo = (token: string) =>
  apiRequest<DashboardResumo>('/dashboard/resumo', { token })

export const listarAuditorias = (
  token: string,
  page: number,
  status?: StatusAuditoria | null,
) => {
  const q = new URLSearchParams({ page: String(page), size: '20' })
  if (status) q.set('status', status)
  return apiRequest<PaginaResponse<AuditoriaResumo>>(`/auditorias?${q}`, { token })
}