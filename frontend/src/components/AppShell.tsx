import AccountTreeOutlinedIcon from '@mui/icons-material/AccountTreeOutlined'
import AssessmentOutlinedIcon from '@mui/icons-material/AssessmentOutlined'
import CategoryOutlinedIcon from '@mui/icons-material/CategoryOutlined'
import LogoutOutlinedIcon from '@mui/icons-material/LogoutOutlined'
import Box from '@mui/material/Box'
import Drawer from '@mui/material/Drawer'
import IconButton from '@mui/material/IconButton'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemIcon from '@mui/material/ListItemIcon'
import ListItemText from '@mui/material/ListItemText'
import Toolbar from '@mui/material/Toolbar'
import Typography from '@mui/material/Typography'
import { Link as RouterLink, useLocation } from 'react-router-dom'
import type { ReactNode } from 'react'
import { useAuth } from '../auth/useAuth'
import { SIDEBAR_WIDTH_PX } from '../theme'

export function AppShell({ children }: { children: ReactNode }) {
  const { usuario, logout } = useAuth()
  const loc = useLocation()
  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Drawer variant="permanent" sx={{ width: SIDEBAR_WIDTH_PX, '& .MuiDrawer-paper': { width: SIDEBAR_WIDTH_PX } }}>
        <Toolbar><Typography sx={{ fontWeight: 700 }}>SGA</Typography></Toolbar>
        <List sx={{ flex: 1 }}>
          <ListItemButton
            component={RouterLink}
            to="/"
            selected={loc.pathname === '/' || loc.pathname.startsWith('/auditorias/')}
          >
            <ListItemIcon sx={{ color: 'inherit', minWidth: 40 }}><AssessmentOutlinedIcon /></ListItemIcon>
            <ListItemText primary="Auditorias" />
          </ListItemButton>
          {usuario?.role === 'ADMIN' && (
            <>
              <ListItemButton component={RouterLink} to="/admin/tipos-negocio" selected={loc.pathname.startsWith('/admin/tipos-negocio')}>
                <ListItemIcon sx={{ color: 'inherit', minWidth: 40 }}><AccountTreeOutlinedIcon /></ListItemIcon>
                <ListItemText primary="Tipos de negócio" />
              </ListItemButton>
              <ListItemButton component={RouterLink} to="/admin/catalogo-atividades" selected={loc.pathname.startsWith('/admin/catalogo-atividades')}>
                <ListItemIcon sx={{ color: 'inherit', minWidth: 40 }}><CategoryOutlinedIcon /></ListItemIcon>
                <ListItemText primary="Catálogo padrão" />
              </ListItemButton>
            </>
          )}
        </List>
        <Box sx={{ p: 2 }}>
          <Typography variant="body2" noWrap>{usuario?.nome_completo}</Typography>
          <IconButton onClick={logout} aria-label="Sair"><LogoutOutlinedIcon /></IconButton>
        </Box>
      </Drawer>
      <Box component="main" sx={{ flex: 1, p: 3 }}>{children}</Box>
    </Box>
  )
}