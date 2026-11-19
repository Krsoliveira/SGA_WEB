import { apiRequest } from './client'
import type {
  AtividadeUpdateBody,
  AuditoriaCreateBody,
  AuditoriaDetalhe,
  AuditoriaResumo,
  ComparativoVisitaOutput,
  DashboardResumo,
  PaginaResponse,
  PlanoAcaoUpdateBody,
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

export const obterComparativoVisita = (token: string, auditoriaId: number) =>
  apiRequest<ComparativoVisitaOutput>(`/auditorias/${auditoriaId}/comparativo-visita`, { token })

export const atualizarPlanoAcao = (
  token: string,
  auditoriaId: number,
  body: PlanoAcaoUpdateBody,
) => apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/plano-acao`, { method: 'PUT', token, body })

export const atualizarAtividade = (
  token: string,
  auditoriaId: number,
  atividadeId: number,
  body: AtividadeUpdateBody,
) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/atividades/${atividadeId}`, {
    method: 'PATCH',
    token,
    body,
  })