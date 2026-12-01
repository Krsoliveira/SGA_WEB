import { apiRequest } from './client'
import type {
  AtividadeCreateBody,
  AtividadeUpdateBody,
  AtividadeCatalogoIncluirBody,
  AuditoriaCreateBody,
  AuditoriaDetalhe,
  AuditoriaResumo,
  AuditoriaUpdateBody,
  CatalogoAtividadePadraoOutput,
  ComparativoVisitaOutput,
  DashboardResumo,
  HistoricoVisitasAtividadeOutput,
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

export const atualizarAuditoria = (
  token: string,
  auditoriaId: number,
  body: AuditoriaUpdateBody,
) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}`, {
    method: 'PATCH',
    token,
    body,
  })

export const obterComparativoVisita = (token: string, auditoriaId: number) =>
  apiRequest<ComparativoVisitaOutput>(`/auditorias/${auditoriaId}/comparativo-visita`, { token })

export const atualizarPlanoAcao = (
  token: string,
  auditoriaId: number,
  body: PlanoAcaoUpdateBody,
) => apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/plano-acao`, { method: 'PUT', token, body })

export const criarAtividade = (token: string, auditoriaId: number, body: AtividadeCreateBody) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/atividades`, {
    method: 'POST',
    token,
    body,
  })

export const listarCatalogoNaoVinculadoAuditoria = (token: string, auditoriaId: number) =>
  apiRequest<CatalogoAtividadePadraoOutput[]>(
    `/auditorias/${auditoriaId}/catalogo-nao-vinculado`,
    { token },
  )

export const incluirAtividadeCatalogo = (
  token: string,
  auditoriaId: number,
  body: AtividadeCatalogoIncluirBody,
) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/atividades/catalogo`, {
    method: 'POST',
    token,
    body,
  })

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

export const obterHistoricoVisitasAtividade = (
  token: string,
  auditoriaId: number,
  atividadeId: number,
) =>
  apiRequest<HistoricoVisitasAtividadeOutput>(
    `/auditorias/${auditoriaId}/atividades/${atividadeId}/historico-visitas`,
    { token },
  )

export const submeterAuditoria = (token: string, auditoriaId: number) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/submeter`, { method: 'POST', token })

export const aprovarAuditoria = (
  token: string,
  auditoriaId: number,
  body: { justificativa_override?: string } = {},
) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/aprovar`, {
    method: 'POST',
    token,
    body,
  })

export const rejeitarAuditoria = (
  token: string,
  auditoriaId: number,
  body: { notas_revisao: string },
) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/rejeitar`, {
    method: 'POST',
    token,
    body,
  })

export const concluirAuditoria = (
  token: string,
  auditoriaId: number,
  body: { contexto_apresentacao: string },
) =>
  apiRequest<AuditoriaDetalhe>(`/auditorias/${auditoriaId}/concluir`, {
    method: 'POST',
    token,
    body,
  })