import { apiRequest } from './client'
import type { PaginaResponse, Role, UsuarioOutput } from '../types/api'

export const listarUsuarios = (
  token: string,
  params: {
    page?: number
    size?: number
    busca?: string
    role?: Role | ''
    ativo?: boolean | null
  } = {},
) => {
  const q = new URLSearchParams({
    page: String(params.page ?? 1),
    size: String(params.size ?? 100),
  })
  if (params.busca && params.busca.trim()) q.set('busca', params.busca.trim())
  if (params.role) q.set('role', params.role)
  if (params.ativo !== undefined && params.ativo !== null) q.set('ativo', String(params.ativo))
  return apiRequest<PaginaResponse<UsuarioOutput>>(`/usuarios?${q}`, { token })
}

export const obterUsuario = (token: string, usuarioId: number) =>
  apiRequest<UsuarioOutput>(`/usuarios/${usuarioId}`, { token })

export const criarUsuario = (
  token: string,
  body: {
    codigo: string
    nome_completo: string
    username: string
    senha: string
    role: Role
    gerente_id?: number | null
    cargo_funcional?: string | null
    data_admissao?: string | null
    ativo?: boolean
  },
) =>
  apiRequest<UsuarioOutput>('/usuarios', {
    method: 'POST',
    token,
    body,
  })

export const atualizarUsuario = (
  token: string,
  usuarioId: number,
  body: {
    nome_completo?: string
    username?: string
    role?: Role
    gerente_id?: number | null
    cargo_funcional?: string | null
    data_admissao?: string | null
    ativo?: boolean
    nova_senha?: string
  },
) =>
  apiRequest<UsuarioOutput>(`/usuarios/${usuarioId}`, {
    method: 'PATCH',
    token,
    body,
  })

export const desativarUsuario = (token: string, usuarioId: number) =>
  apiRequest<UsuarioOutput>(`/usuarios/${usuarioId}`, {
    method: 'DELETE',
    token,
  })
