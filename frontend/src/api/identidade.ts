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

export const listarCatalogoAtividades = (token: string, tipoNegocioId?: number) => {
  const q = new URLSearchParams({ page: '1', size: '100' })
  if (tipoNegocioId) q.set('tipo_negocio_id', String(tipoNegocioId))
  return apiRequest<PaginaResponse<CatalogoAtividadePadraoOutput>>(
    `/catalogo-atividades-padrao?${q}`,
    { token },
  )
}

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

export const atualizarCatalogoPeso = (token: string, id: number, peso: string) =>
  apiRequest<CatalogoAtividadePadraoOutput>(`/catalogo-atividades-padrao/${id}`, {
    method: 'PATCH',
    token,
    body: { peso },
  })

export const listarHistoricoPeso = (token: string, catalogoId: number) =>
  apiRequest<PaginaResponse<CatalogoPesoHistoricoOutput>>(
    `/catalogo-atividades-padrao/${catalogoId}/historico-peso?page=1&size=50`,
    { token },
  )