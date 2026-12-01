import { apiRequest } from './client'
import type { CategoriaOutput, FilialCatalogoItem, FilialOutput, PaginaResponse } from '../types/api'

export const listarFiliais = (
  token: string,
  params: { page?: number; size?: number; busca?: string; ativa?: boolean | null } = {},
) => {
  const q = new URLSearchParams({ page: String(params.page ?? 1), size: String(params.size ?? 100) })
  if (params.busca && params.busca.trim()) {
    q.set('busca', params.busca.trim())
  }
  if (params.ativa !== undefined && params.ativa !== null) {
    q.set('ativa', String(params.ativa))
  }
  return apiRequest<PaginaResponse<FilialOutput>>(`/filiais?${q}`, { token })
}

export const listarFiliaisAtivas = (token: string) => listarFiliais(token, { ativa: true })

export const obterFilial = (token: string, filialId: number) =>
  apiRequest<FilialOutput>(`/filiais/${filialId}`, { token })

export const criarFilial = (
  token: string,
  body: {
    nome: string
    cidade: string
    uf?: string | null
    gestor_nome?: string | null
    gestor_tratamento?: string | null
    centro_custo?: string | null
    tipo_negocio_id: number
    catalogo_padrao_ids: number[]
    catalogo_itens?: FilialCatalogoItem[]
    ativa?: boolean
  },
) => apiRequest<FilialOutput>('/filiais', { method: 'POST', token, body: { ativa: true, ...body } })

export const atualizarFilial = (
  token: string,
  filialId: number,
  body: {
    nome?: string
    cidade?: string
    uf?: string | null
    gestor_nome?: string | null
    gestor_tratamento?: string | null
    centro_custo?: string | null
    tipo_negocio_id?: number
    catalogo_padrao_ids?: number[]
    catalogo_itens?: FilialCatalogoItem[]
    ativa?: boolean
  },
) =>
  apiRequest<FilialOutput>(`/filiais/${filialId}`, {
    method: 'PATCH',
    token,
    body,
  })

export const desativarFilial = (token: string, filialId: number) =>
  apiRequest<FilialOutput>(`/filiais/${filialId}`, {
    method: 'DELETE',
    token,
  })

export const listarCategorias = (
  token: string,
  params: { page?: number; size?: number; ativa?: boolean | null } = {},
) => {
  const q = new URLSearchParams({ page: String(params.page ?? 1), size: String(params.size ?? 100) })
  if (params.ativa !== undefined && params.ativa !== null) {
    q.set('ativa', String(params.ativa))
  }
  return apiRequest<PaginaResponse<CategoriaOutput>>(`/categorias?${q}`, { token })
}

export const listarCategoriasAtivas = (token: string) => listarCategorias(token, { ativa: true })

export const criarCategoria = (token: string, body: { nome: string; ativa?: boolean }) =>
  apiRequest<CategoriaOutput>('/categorias', { method: 'POST', token, body: { ativa: true, ...body } })