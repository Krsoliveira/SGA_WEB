import { apiRequest } from './client'
import type { CategoriaOutput, FilialOutput, PaginaResponse } from '../types/api'

export const listarFiliaisAtivas = (token: string) => {
  const q = new URLSearchParams({ page: '1', size: '100', ativa: 'true' })
  return apiRequest<PaginaResponse<FilialOutput>>(`/filiais?${q}`, { token })
}

export const listarCategoriasAtivas = (token: string) => {
  const q = new URLSearchParams({ page: '1', size: '100', ativa: 'true' })
  return apiRequest<PaginaResponse<CategoriaOutput>>(`/categorias?${q}`, { token })
}