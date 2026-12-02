import { ApiError, apiBaseUrl, apiRequest } from './client'
import type {
  AnexoAuditoria,
  AnotacaoRevisaoOutput,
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
  ProblemDetails,
} from '../types/api'
import { type FiltrosListaAuditorias, montarQueryListaAuditorias } from '../utils/auditoriasQuery'

async function lancarApiError(res: Response): Promise<never> {
  let problem: ProblemDetails = { status: res.status }
  try {
    problem = (await res.json()) as ProblemDetails
  } catch {
    /* fallback */
  }
  throw new ApiError(res.status, problem)
}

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

export const listarAnotacoesAtividade = (
  token: string,
  auditoriaId: number,
  atividadeId: number,
  page = 1,
  size = 50,
) =>
  apiRequest<PaginaResponse<AnotacaoRevisaoOutput>>(
    `/auditorias/${auditoriaId}/atividades/${atividadeId}/anotacoes?page=${page}&size=${size}`,
    { token },
  )

export const criarAnotacaoRevisao = (
  token: string,
  auditoriaId: number,
  atividadeId: number,
  obs_revisor: string,
) =>
  apiRequest<AnotacaoRevisaoOutput>(
    `/auditorias/${auditoriaId}/atividades/${atividadeId}/anotacoes`,
    {
      method: 'POST',
      token,
      body: { obs_revisor },
    },
  )

export const responderAnotacaoRevisao = (
  token: string,
  auditoriaId: number,
  atividadeId: number,
  anotacaoId: number,
  obs_auditor: string,
) =>
  apiRequest<AnotacaoRevisaoOutput>(
    `/auditorias/${auditoriaId}/atividades/${atividadeId}/anotacoes/${anotacaoId}/responder`,
    {
      method: 'PATCH',
      token,
      body: { obs_auditor },
    },
  )

export const sanarAnotacaoRevisao = (
  token: string,
  auditoriaId: number,
  atividadeId: number,
  anotacaoId: number,
) =>
  apiRequest<AnotacaoRevisaoOutput>(
    `/auditorias/${auditoriaId}/atividades/${atividadeId}/anotacoes/${anotacaoId}/sanar`,
    {
      method: 'POST',
      token,
    },
  )

export const marcarAnotacaoLida = (
  token: string,
  auditoriaId: number,
  atividadeId: number,
  anotacaoId: number,
) =>
  apiRequest<AnotacaoRevisaoOutput>(
    `/auditorias/${auditoriaId}/atividades/${atividadeId}/anotacoes/${anotacaoId}/marcar-lida`,
    {
      method: 'POST',
      token,
    },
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

export async function enviarAnexoAuditoria(
  token: string,
  auditoriaId: number,
  arquivo: File,
): Promise<AnexoAuditoria> {
  const formData = new FormData()
  formData.append('arquivo', arquivo)

  const res = await fetch(`${apiBaseUrl()}/auditorias/${auditoriaId}/anexos`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  })

  if (!res.ok) {
    return lancarApiError(res)
  }
  return (await res.json()) as AnexoAuditoria
}

export async function baixarAnexoAuditoria(
  token: string,
  auditoriaId: number,
  anexoId: number,
): Promise<Blob> {
  const res = await fetch(`${apiBaseUrl()}/auditorias/${auditoriaId}/anexos/${anexoId}/download`, {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    return lancarApiError(res)
  }
  return await res.blob()
}

export const removerAnexoAuditoria = (
  token: string,
  auditoriaId: number,
  anexoId: number,
): Promise<void> =>
  apiRequest<void>(`/auditorias/${auditoriaId}/anexos/${anexoId}`, {
    method: 'DELETE',
    token,
  })

export async function baixarPdfAuditoria(token: string, auditoriaId: number): Promise<Blob> {
  const res = await fetch(`${apiBaseUrl()}/auditorias/${auditoriaId}/pdf`, {
    method: 'GET',
    headers: {
      Accept: 'application/pdf',
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    return lancarApiError(res)
  }
  return await res.blob()
}