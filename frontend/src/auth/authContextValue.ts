import { createContext } from 'react'
import type { UsuarioOutput } from '../types/api'

export interface AuthContextValue {
  usuario: UsuarioOutput | null
  token: string | null
  carregando: boolean
  login: (id: string, senha: string) => Promise<void>
  logout: () => void
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined)
