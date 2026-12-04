import KeyOutlinedIcon from '@mui/icons-material/KeyOutlined'
import LogoutOutlinedIcon from '@mui/icons-material/LogoutOutlined'
import Box from '@mui/material/Box'
import CircularProgress from '@mui/material/CircularProgress'
import Divider from '@mui/material/Divider'
import Drawer from '@mui/material/Drawer'
import IconButton from '@mui/material/IconButton'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemIcon from '@mui/material/ListItemIcon'
import ListItemText from '@mui/material/ListItemText'
import ListSubheader from '@mui/material/ListSubheader'
import Toolbar from '@mui/material/Toolbar'
import Typography from '@mui/material/Typography'
import { Link as RouterLink, Outlet, useLocation } from 'react-router-dom'
import { type ReactNode, Suspense } from 'react'
import { useAuth } from '../auth/useAuth'
import { SIDEBAR_WIDTH_PX } from '../theme'
import { HUB_NAV_SECOES, itemAtivo } from './hubNav'

export function AppShell({ children }: { children?: ReactNode }) {
  const { usuario, logout } = useAuth()
  const loc = useLocation()
  const role = usuario?.role

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Drawer
        variant="permanent"
        sx={{ width: SIDEBAR_WIDTH_PX, '& .MuiDrawer-paper': { width: SIDEBAR_WIDTH_PX } }}
      >
        <Toolbar>
          <Typography sx={{ fontWeight: 700 }}>SGA</Typography>
        </Toolbar>
        <List sx={{ flex: 1, px: 1 }}>
          {HUB_NAV_SECOES.map((secao) => {
            const itens = secao.itens.filter((item) => !item.papeis || (role && item.papeis.includes(role)))
            if (itens.length === 0) return null
            return (
              <Box key={secao.titulo} component="li" sx={{ mb: 1 }}>
                <ListSubheader
                  component="div"
                  sx={{
                    bgcolor: 'transparent',
                    color: 'grey.400',
                    lineHeight: '32px',
                    px: 1,
                  }}
                >
                  {secao.titulo}
                </ListSubheader>
                <List disablePadding>
                  {itens.map((item) => {
                    const Icone = item.icone
                    const selected = itemAtivo(loc.pathname, item)
                    return (
                      <ListItemButton
                        key={item.para}
                        component={RouterLink}
                        to={item.para}
                        selected={selected}
                        sx={{ borderRadius: 1 }}
                      >
                        <ListItemIcon sx={{ color: 'inherit', minWidth: 40 }}>
                          <Icone fontSize="small" />
                        </ListItemIcon>
                        <ListItemText
                          primary={item.rotulo}
                          slotProps={{ primary: { variant: 'body2' } }}
                        />
                      </ListItemButton>
                    )
                  })}
                </List>
              </Box>
            )
          })}
        </List>
        <Divider sx={{ borderColor: 'rgba(248, 250, 252, 0.12)' }} />
        <Box sx={{ p: 2 }}>
          <Typography variant="body2" noWrap title={usuario?.nome_completo}>
            {usuario?.nome_completo}
          </Typography>
          {usuario?.cargo_funcional && (
            <Typography
              variant="caption"
              color="grey.300"
              noWrap
              title={usuario.cargo_funcional}
              sx={{ display: 'block' }}
            >
              {usuario.cargo_funcional}
            </Typography>
          )}
          <Typography variant="caption" color="grey.400" sx={{ display: 'block' }}>
            {usuario?.role}
          </Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mt: 1 }}>
            <IconButton
              component={RouterLink}
              to="/perfil/senha"
              aria-label="Alterar senha"
              title="Alterar senha"
              sx={{ color: 'grey.300' }}
            >
              <KeyOutlinedIcon fontSize="small" />
            </IconButton>
            <IconButton
              onClick={logout}
              aria-label="Sair"
              title="Sair"
              sx={{ color: 'grey.300' }}
            >
              <LogoutOutlinedIcon fontSize="small" />
            </IconButton>
          </Box>
        </Box>
      </Drawer>
      <Box component="main" sx={{ flex: 1, p: 3, maxWidth: 1200 }}>
        {children ?? (
          <Suspense
            fallback={
              <Box sx={{ display: 'grid', placeItems: 'center', minHeight: '50vh' }}>
                <CircularProgress />
              </Box>
            }
          >
            <Outlet />
          </Suspense>
        )}
      </Box>
    </Box>
  )
}