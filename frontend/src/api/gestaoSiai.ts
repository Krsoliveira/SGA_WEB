import { apiRequest } from './client'
import type {
  PaginaResponse,
  PendenciaCreateBody,
  PendenciaOutput,
  PendenciaUpdateBody,
  RecuperacaoCreateBody,
  RecuperacaoOutput,
  SituacaoPendencia,
} from '../types/api'

export interface FiltrosPendencias {
  page?: number
  size?: number
  filial_id?: number | null
  situacao?: SituacaoPendencia | null
  auditoria_origem_id?: number | null
}

export interface FiltrosRecuperacoes {
  page?: number
  size?: number
  filial_id?: number | null
  auditoria_id?: number | null
}

export const listarPendencias = (token: string, filtros: FiltrosPendencias = {}) => {
  const q = new URLSearchParams({
    page: String(filtros.page ?? 1),
    size: String(filtros.size ?? 20),
  })
  if (filtros.filial_id != null) {
    q.set('filial_id', String(filtros.filial_id))
  }
  if (filtros.situacao) {
    q.set('situacao', filtros.situacao)
  }
  if (filtros.auditoria_origem_id != null) {
    q.set('auditoria_origem_id', String(filtros.auditoria_origem_id))
  }
  return apiRequest<PaginaResponse<PendenciaOutput>>(`/pendencias?${q}`, { token })
}

export const criarPendenciaAuditoria = (
  token: string,
  auditoriaId: number,
  body: PendenciaCreateBody,
) =>
  apiRequest<PendenciaOutput>(`/auditorias/${auditoriaId}/pendencias`, {
    method: 'POST',
    token,
    body,
  })

export const atualizarPendencia = (
  token: string,
  pendenciaId: number,
  body: PendenciaUpdateBody,
) =>
  apiRequest<PendenciaOutput>(`/pendencias/${pendenciaId}`, {
    method: 'PATCH',
    token,
    body,
  })

export const listarRecuperacoes = (token: string, filtros: FiltrosRecuperacoes = {}) => {
  const q = new URLSearchParams({
    page: String(filtros.page ?? 1),
    size: String(filtros.size ?? 20),
  })
  if (filtros.filial_id != null) {
    q.set('filial_id', String(filtros.filial_id))
  }
  if (filtros.auditoria_id != null) {
    q.set('auditoria_id', String(filtros.auditoria_id))
  }
  return apiRequest<PaginaResponse<RecuperacaoOutput>>(`/recuperacoes?${q}`, { token })
}

export const criarRecuperacaoAuditoria = (
  token: string,
  auditoriaId: number,
  body: RecuperacaoCreateBody,
) =>
  apiRequest<RecuperacaoOutput>(`/auditorias/${auditoriaId}/recuperacoes`, {
    method: 'POST',
    token,
    body,
  })

export const removerRecuperacao = (token: string, recuperacaoId: number) =>
  apiRequest<void>(`/recuperacoes/${recuperacaoId}`, {
    method: 'DELETE',
    token,
  })
