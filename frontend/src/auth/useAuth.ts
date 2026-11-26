import { useContext } from 'react'
import { AuthContext, type AuthContextValue } from './authContextValue'

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth fora de AuthProvider')
  return ctx
}