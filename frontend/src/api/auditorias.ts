import { apiRequest } from './client'
import type {
  AuditoriaCreateBody,
  AuditoriaDetalhe,
  AuditoriaResumo,
  DashboardResumo,
  PaginaResponse,
} from '../types/api'
import { type FiltrosListaAuditorias, montarQueryListaAuditorias } from '../utils/auditoriasQuery'

export const fetchDashboardResumo = (token: string) =>
  apiRequest<DashboardResumo>('/dashboard/resumo', { token })

export const listarAuditorias = (token: string, filtros: FiltrosListaAuditorias) => {
  const q = montarQueryListaAuditorias(filtros)
  return apiRequest<PaginaResponse<AuditoriaResumo>>(`/auditorias?${q}`, { token })
}

export const obterAuditoria = (token: string, auditoriaId: number) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}`, { token })

export const criarAuditoria = (token: string, body: AuditoriaCreateBody) =>
  apiRequest<AuditoriaDetalhe>('/auditorias', { method: 'POST', token, body })