import { apiRequest } from './client'
import type {
  CronogramaVisitaCreateBody,
  CronogramaVisitaOutput,
  CronogramaVisitaUpdateBody,
  LinhaPlanejamentoAnualOutput,
  MatrizPlanejamentoAnualOutput,
  PaginaResponse,
  PlanejamentoAnualMetaBody,
  SituacaoCronograma,
} from '../types/api'

export interface FiltrosCronograma {
  page?: number
  size?: number
  ano?: number | null
  trimestre?: number | null
  filial_id?: number | null
  situacao?: SituacaoCronograma | null
}

export const obterMatrizPlanejamentoAnual = (token: string, ano: number) =>
  apiRequest<MatrizPlanejamentoAnualOutput>(`/planejamento-anual?ano=${encodeURIComponent(String(ano))}`, {
    token,
  })

export const salvarMetaPlanejamentoAnual = (
  token: string,
  ano: number,
  filialId: number,
  body: PlanejamentoAnualMetaBody,
) =>
  apiRequest<LinhaPlanejamentoAnualOutput>(`/planejamento-anual/${ano}/filiais/${filialId}`, {
    method: 'PUT',
    token,
    body,
  })

export const listarCronograma = (token: string, params: FiltrosCronograma = {}) => {
  const q = new URLSearchParams({
    page: String(params.page ?? 1),
    size: String(params.size ?? 20),
  })
  if (params.ano != null) {
    q.set('ano', String(params.ano))
  }
  if (params.trimestre != null) {
    q.set('trimestre', String(params.trimestre))
  }
  if (params.filial_id != null) {
    q.set('filial_id', String(params.filial_id))
  }
  if (params.situacao) {
    q.set('situacao', params.situacao)
  }
  return apiRequest<PaginaResponse<CronogramaVisitaOutput>>(`/cronograma?${q}`, { token })
}

export const criarVisitaCronograma = (token: string, body: CronogramaVisitaCreateBody) =>
  apiRequest<CronogramaVisitaOutput>('/cronograma', {
    method: 'POST',
    token,
    body,
  })

export const atualizarVisitaCronograma = (
  token: string,
  visitaId: number,
  body: CronogramaVisitaUpdateBody,
) =>
  apiRequest<CronogramaVisitaOutput>(`/cronograma/${visitaId}`, {
    method: 'PATCH',
    token,
    body,
  })

export const removerVisitaCronograma = (token: string, visitaId: number) =>
  apiRequest<void>(`/cronograma/${visitaId}`, {
    method: 'DELETE',
    token,
  })
