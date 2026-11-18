import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'

export function AdminRoute() {
  const { usuario } = useAuth()
  if (usuario?.role !== 'ADMIN') {
    return <Navigate to="/" replace />
  }
  return <Outlet />
}