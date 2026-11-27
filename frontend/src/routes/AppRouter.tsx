import Box from '@mui/material/Box'
import CircularProgress from '@mui/material/CircularProgress'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { CatalogoAtividadesPage } from '../pages/admin/CatalogoAtividadesPage'
import { CategoriasPage } from '../pages/admin/CategoriasPage'
import { FiliaisPage } from '../pages/admin/FiliaisPage'
import { TiposNegocioPage } from '../pages/admin/TiposNegocioPage'
import { UsuariosPage } from '../pages/admin/UsuariosPage'
import { AuditoriaDetalhePage } from '../pages/AuditoriaDetalhePage'
import { DashboardPage } from '../pages/DashboardPage'
import { LoginPage } from '../pages/LoginPage'
import { GestorRoute } from './GestorRoute'

function Protected() {
  const { token, usuario, carregando } = useAuth()
  if (carregando) return <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center' }}><CircularProgress /></Box>
  if (!token || !usuario) return <Navigate to="/login" replace />
  return <Outlet />
}

export function AppRouter() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Protected />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/auditorias/:id" element={<AuditoriaDetalhePage />} />
        <Route element={<GestorRoute />}>
          <Route path="/admin/filiais" element={<FiliaisPage />} />
          <Route path="/admin/categorias" element={<CategoriasPage />} />
          <Route path="/admin/tipos-negocio" element={<TiposNegocioPage />} />
          <Route path="/admin/catalogo-atividades" element={<CatalogoAtividadesPage />} />
          <Route path="/admin/usuarios" element={<UsuariosPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}