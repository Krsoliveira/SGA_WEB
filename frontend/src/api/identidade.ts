import { apiRequest } from './client'
import type {
  CatalogoAtividadePadraoOutput,
  CatalogoPesoHistoricoOutput,
  PaginaResponse,
  TipoNegocioOutput,
} from '../types/api'

export const listarTiposNegocio = (token: string, page = 1) => {
  const q = new URLSearchParams({ page: String(page), size: '100' })
  return apiRequest<PaginaResponse<TipoNegocioOutput>>(`/tipos-negocio?${q}`, { token })
}

export const criarTipoNegocio = (
  token: string,
  body: { codigo: string; nome: string; ativa?: boolean },
) => apiRequest<TipoNegocioOutput>('/tipos-negocio', { method: 'POST', token, body })

export const listarCatalogoAtividades = (
  token: string,
  tipoNegocioId?: number,
  params: { busca?: string; ativa?: boolean | null } = {},
) => {
  const q = new URLSearchParams({ page: '1', size: '100' })
  if (tipoNegocioId) q.set('tipo_negocio_id', String(tipoNegocioId))
  if (params.busca && params.busca.trim()) q.set('busca', params.busca.trim())
  if (params.ativa !== undefined && params.ativa !== null) q.set('ativa', String(params.ativa))
  return apiRequest<PaginaResponse<CatalogoAtividadePadraoOutput>>(
    `/catalogo-atividades-padrao?${q}`,
    { token },
  )
}

export const obterCatalogoAtividade = (token: string, id: number) =>
  apiRequest<CatalogoAtividadePadraoOutput>(`/catalogo-atividades-padrao/${id}`, { token })

export const criarCatalogoAtividade = (
  token: string,
  body: {
    tipo_negocio_id: number
    titulo: string
    descricao?: string | null
    peso?: string
    ativa?: boolean
  },
) =>
  apiRequest<CatalogoAtividadePadraoOutput>('/catalogo-atividades-padrao', {
    method: 'POST',
    token,
    body,
  })

export const atualizarCatalogoAtividade = (
  token: string,
  id: number,
  body: {
    titulo?: string
    descricao?: string | null
    peso?: string
    ativa?: boolean
  },
) =>
  apiRequest<CatalogoAtividadePadraoOutput>(`/catalogo-atividades-padrao/${id}`, {
    method: 'PATCH',
    token,
    body,
  })

export const desativarCatalogoAtividade = (token: string, id: number) =>
  apiRequest<CatalogoAtividadePadraoOutput>(`/catalogo-atividades-padrao/${id}`, {
    method: 'DELETE',
    token,
  })

export const atualizarCatalogoPeso = (token: string, id: number, peso: string) =>
  atualizarCatalogoAtividade(token, id, { peso })

export const listarHistoricoPeso = (token: string, catalogoId: number) =>
  apiRequest<PaginaResponse<CatalogoPesoHistoricoOutput>>(
    `/catalogo-atividades-padrao/${catalogoId}/historico-peso?page=1&size=50`,
    { token },
  )