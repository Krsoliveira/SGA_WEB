import { apiRequest } from './client'
import type { TokenResponse, UsuarioOutput } from '../types/api'

export const login = (identificador: string, senha: string) =>
  apiRequest<TokenResponse>('/auth/login', { method: 'POST', body: { identificador, senha } })

export const fetchPerfil = (token: string) =>
  apiRequest<UsuarioOutput>('/perfil', { token })