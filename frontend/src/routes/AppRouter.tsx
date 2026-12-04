import Box from '@mui/material/Box'
import CircularProgress from '@mui/material/CircularProgress'
import { lazy, Suspense } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { AppShell } from '../components/AppShell'
import { GestorRoute } from './GestorRoute'

const CatalogoAtividadesPage = lazy(() =>
  import('../pages/admin/CatalogoAtividadesPage').then((m) => ({ default: m.CatalogoAtividadesPage })),
)
const CategoriasPage = lazy(() =>
  import('../pages/admin/CategoriasPage').then((m) => ({ default: m.CategoriasPage })),
)
const FiliaisPage = lazy(() =>
  import('../pages/admin/FiliaisPage').then((m) => ({ default: m.FiliaisPage })),
)
const TiposNegocioPage = lazy(() =>
  import('../pages/admin/TiposNegocioPage').then((m) => ({ default: m.TiposNegocioPage })),
)
const UsuariosPage = lazy(() =>
  import('../pages/admin/UsuariosPage').then((m) => ({ default: m.UsuariosPage })),
)
const AuditoriaDetalhePage = lazy(() =>
  import('../pages/AuditoriaDetalhePage').then((m) => ({ default: m.AuditoriaDetalhePage })),
)
const DashboardPage = lazy(() =>
  import('../pages/DashboardPage').then((m) => ({ default: m.DashboardPage })),
)
const LoginPage = lazy(() =>
  import('../pages/LoginPage').then((m) => ({ default: m.LoginPage })),
)
const PerfilSenhaPage = lazy(() =>
  import('../pages/PerfilSenhaPage').then((m) => ({ default: m.PerfilSenhaPage })),
)
const PendenciasRecuperacoesPage = lazy(() =>
  import('../pages/PendenciasRecuperacoesPage').then((m) => ({
    default: m.PendenciasRecuperacoesPage,
  })),
)
const PlanejamentoCronogramaPage = lazy(() =>
  import('../pages/PlanejamentoCronogramaPage').then((m) => ({
    default: m.PlanejamentoCronogramaPage,
  })),
)

function Protected() {
  const { token, usuario, carregando } = useAuth()
  if (carregando) return <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center' }}><CircularProgress /></Box>
  if (!token || !usuario) return <Navigate to="/login" replace />
  return <Outlet />
}

export function AppRouter() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <Suspense
            fallback={
              <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center' }}>
                <CircularProgress />
              </Box>
            }
          >
            <LoginPage />
          </Suspense>
        }
      />
      <Route element={<Protected />}>
        <Route element={<AppShell />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/auditorias/:id" element={<AuditoriaDetalhePage />} />
          <Route path="/gestao/pendencias" element={<PendenciasRecuperacoesPage />} />
          <Route path="/gestao/planejamento" element={<PlanejamentoCronogramaPage />} />
          <Route path="/perfil/senha" element={<PerfilSenhaPage />} />
          <Route element={<GestorRoute />}>
            <Route path="/admin/filiais" element={<FiliaisPage />} />
            <Route path="/admin/categorias" element={<CategoriasPage />} />
            <Route path="/admin/tipos-negocio" element={<TiposNegocioPage />} />
            <Route path="/admin/catalogo-atividades" element={<CatalogoAtividadesPage />} />
            <Route path="/admin/usuarios" element={<UsuariosPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}