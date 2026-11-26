import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { fetchPerfil, login as loginApi } from '../api/auth'
import type { UsuarioOutput } from '../types/api'
import { AuthContext } from './authContextValue'
import { clearAccessToken, readAccessToken, writeAccessToken } from './tokenStorage'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<UsuarioOutput | null>(null)
  const [token, setToken] = useState<string | null>(() => readAccessToken())
  const [carregando, setCarregando] = useState(Boolean(readAccessToken()))

  useEffect(() => {
    const t = readAccessToken()
    if (!t) {
      return
    }
    fetchPerfil(t)
      .then((p) => {
        setToken(t)
        setUsuario(p)
      })
      .catch(() => {
        clearAccessToken()
        setToken(null)
      })
      .finally(() => setCarregando(false))
  }, [])

  const login = useCallback(async (id: string, senha: string) => {
    const r = await loginApi(id, senha)
    writeAccessToken(r.access_token)
    setToken(r.access_token)
    setUsuario(r.usuario)
  }, [])

  const logout = useCallback(() => {
    clearAccessToken()
    setToken(null)
    setUsuario(null)
  }, [])

  const value = useMemo(
    () => ({ usuario, token, carregando, login, logout }),
    [usuario, token, carregando, login, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}