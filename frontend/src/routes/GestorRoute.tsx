import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'

/** Cadastros organizacionais: ADMIN e MANAGER (API GestorOrganizacional). */
export function GestorRoute() {
  const { usuario } = useAuth()
  if (usuario?.role !== 'ADMIN' && usuario?.role !== 'MANAGER') {
    return <Navigate to="/" replace />
  }
  return <Outlet />
}