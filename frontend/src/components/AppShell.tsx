import ChevronLeftOutlinedIcon from '@mui/icons-material/ChevronLeftOutlined'
import ChevronRightOutlinedIcon from '@mui/icons-material/ChevronRightOutlined'
import KeyOutlinedIcon from '@mui/icons-material/KeyOutlined'
import LogoutOutlinedIcon from '@mui/icons-material/LogoutOutlined'
import MenuOutlinedIcon from '@mui/icons-material/MenuOutlined'
import NavigateNextOutlinedIcon from '@mui/icons-material/NavigateNextOutlined'
import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import Breadcrumbs from '@mui/material/Breadcrumbs'
import CircularProgress from '@mui/material/CircularProgress'
import Divider from '@mui/material/Divider'
import Drawer from '@mui/material/Drawer'
import IconButton from '@mui/material/IconButton'
import Link from '@mui/material/Link'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemIcon from '@mui/material/ListItemIcon'
import ListItemText from '@mui/material/ListItemText'
import ListSubheader from '@mui/material/ListSubheader'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { type ReactNode, Suspense, useState } from 'react'
import { Link as RouterLink, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { SIDEBAR_RAIL_WIDTH_PX, SIDEBAR_WIDTH_PX } from '../theme'
import type { Role } from '../types/api'
import { HUB_NAV_SECOES, itemAtivo } from './hubNav'
import { SemanticStatusBadge } from './SemanticStatusBadge'

const SIDEBAR_MARGIN_PX = 12

const PAPEL_LABEL: Record<Role, string> = {
  ADMIN: 'Administrador',
  MANAGER: 'Gestor',
  AUDITOR: 'Auditor',
}

type Crumb = { label: string; to?: string }

function construirBreadcrumbs(pathname: string): Crumb[] {
  if (pathname === '/') {
    return [{ label: 'SGA', to: '/' }, { label: 'Auditorias' }]
  }
  if (pathname.startsWith('/auditorias/')) {
    return [
      { label: 'SGA', to: '/' },
      { label: 'Auditorias', to: '/' },
      { label: 'Detalhes da auditoria' },
    ]
  }
  if (pathname.startsWith('/gestao/pendencias')) {
    return [{ label: 'SGA', to: '/' }, { label: 'Pendências e Recuperações' }]
  }
  if (pathname.startsWith('/gestao/planejamento')) {
    return [{ label: 'SGA', to: '/' }, { label: 'Planejamento & Cronograma' }]
  }
  if (pathname.startsWith('/perfil/senha')) {
    return [{ label: 'SGA', to: '/' }, { label: 'Alterar senha' }]
  }
  if (pathname.startsWith('/admin/catalogo-atividades')) {
    return [
      { label: 'SGA', to: '/' },
      { label: 'Cadastros' },
      { label: 'Atividades padrão' },
    ]
  }
  if (pathname.startsWith('/admin/tipos-negocio')) {
    return [
      { label: 'SGA', to: '/' },
      { label: 'Cadastros' },
      { label: 'Tipos de negócio' },
    ]
  }
  if (pathname.startsWith('/admin/filiais')) {
    return [
      { label: 'SGA', to: '/' },
      { label: 'Cadastros' },
      { label: 'Unidades (filiais)' },
    ]
  }
  if (pathname.startsWith('/admin/categorias')) {
    return [
      { label: 'SGA', to: '/' },
      { label: 'Cadastros' },
      { label: 'Categorias' },
    ]
  }
  if (pathname.startsWith('/admin/usuarios')) {
    return [
      { label: 'SGA', to: '/' },
      { label: 'Cadastros' },
      { label: 'Colaboradores' },
    ]
  }
  return [{ label: 'SGA', to: '/' }]
}

function extrairIniciais(nome?: string): string {
  if (!nome) return 'U'
  const partes = nome.trim().split(/\s+/).filter(Boolean)
  if (partes.length === 0) return 'U'
  if (partes.length === 1) return partes[0].slice(0, 2).toUpperCase()
  return `${partes[0][0]}${partes[partes.length - 1][0]}`.toUpperCase()
}

function SgaEmblem() {
  return (
    <Box
      sx={{
        width: 36,
        height: 36,
        borderRadius: '10px',
        display: 'grid',
        placeItems: 'center',
        flexShrink: 0,
        boxShadow: '0 0 16px rgba(56, 189, 248, 0.3)',
        bgcolor: 'rgba(56, 189, 248, 0.08)',
      }}
    >
      <Box
        component="svg"
        viewBox="0 0 36 36"
        width={34}
        height={34}
        aria-hidden
        sx={{ display: 'block' }}
      >
        <defs>
          <linearGradient id="sga-shield-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#38BDF8" />
            <stop offset="100%" stopColor="#1E40AF" />
          </linearGradient>
        </defs>
        <path
          d="M18 3L5.5 8.2v9.1c0 7.7 5.3 14.8 12.5 16.7 7.2-1.9 12.5-9 12.5-16.7V8.2L18 3z"
          fill="url(#sga-shield-grad)"
        />
        <path
          d="M18 5.4L7.8 9.6v7.7c0 6.4 4.3 12.3 10.2 14.1 5.9-1.8 10.2-7.7 10.2-14.1V9.6L18 5.4z"
          fill="none"
          stroke="#7DD3FC"
          strokeOpacity="0.65"
          strokeWidth="1.2"
        />
        <path
          d="M13 18.2l3.4 3.4 7-7.2"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </Box>
    </Box>
  )
}

export function AppShell({ children }: { children?: ReactNode }) {
  const { usuario, logout } = useAuth()
  const loc = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [railMode, setRailMode] = useState(false)
  const role = usuario?.role
  const papelLabel = role ? PAPEL_LABEL[role] : ''
  const breadcrumbs = construirBreadcrumbs(loc.pathname)
  const desktopSidebarWidth = railMode ? SIDEBAR_RAIL_WIDTH_PX : SIDEBAR_WIDTH_PX

  function renderDrawerContent(compact: boolean, showRailToggle: boolean) {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: compact ? 'center' : 'space-between',
            flexDirection: compact ? 'column' : 'row',
            gap: compact ? 1 : 1.25,
            px: compact ? 1.25 : 2,
            py: 2,
            minHeight: 68,
          }}
        >
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 1.5,
              minWidth: 0,
              justifyContent: compact ? 'center' : 'flex-start',
            }}
          >
            <SgaEmblem />
            {!compact && (
              <Box sx={{ minWidth: 0 }}>
                <Typography
                  variant="subtitle1"
                  sx={{ fontWeight: 700, color: '#F1F5F9', lineHeight: 1.2, letterSpacing: '0.01em' }}
                >
                  SGA
                </Typography>
                <Typography
                  variant="caption"
                  sx={{ color: '#94A3B8', display: 'block', lineHeight: 1.3 }}
                  noWrap
                >
                  Gestão de Auditorias
                </Typography>
              </Box>
            )}
          </Box>

          {showRailToggle && (
            <Tooltip
              title={compact ? 'Expandir menu lateral' : 'Recolher menu lateral'}
              placement="right"
            >
              <IconButton
                onClick={() => setRailMode((prev) => !prev)}
                aria-label={compact ? 'Expandir menu lateral' : 'Recolher menu lateral'}
                size="small"
                sx={{
                  color: '#94A3B8',
                  bgcolor: 'rgba(255, 255, 255, 0.04)',
                  border: '1px solid rgba(255, 255, 255, 0.07)',
                  '&:hover': {
                    bgcolor: 'rgba(56, 189, 248, 0.12)',
                    color: '#38BDF8',
                    borderColor: 'rgba(56, 189, 248, 0.28)',
                  },
                }}
              >
                {compact ? (
                  <ChevronRightOutlinedIcon fontSize="small" />
                ) : (
                  <ChevronLeftOutlinedIcon fontSize="small" />
                )}
              </IconButton>
            </Tooltip>
          )}
        </Box>

        <Divider sx={{ borderColor: 'rgba(255, 255, 255, 0.07)' }} />

        <List sx={{ flex: 1, px: compact ? 1 : 1.25, py: 1.5, overflowY: 'auto' }}>
          {HUB_NAV_SECOES.map((secao, secaoIdx) => {
            const itens = secao.itens.filter(
              (item) => !item.papeis || (role && item.papeis.includes(role)),
            )
            if (itens.length === 0) return null
            return (
              <Box key={secao.titulo} component="li" sx={{ mb: 1.5 }}>
                {!compact ? (
                  <ListSubheader
                    component="div"
                    sx={{
                      bgcolor: 'transparent',
                      color: '#64748B',
                      fontSize: '0.6875rem',
                      fontWeight: 700,
                      letterSpacing: '0.08em',
                      textTransform: 'uppercase',
                      lineHeight: '28px',
                      px: 1.25,
                    }}
                  >
                    {secao.titulo}
                  </ListSubheader>
                ) : (
                  secaoIdx > 0 && (
                    <Divider sx={{ my: 1, mx: 1, borderColor: 'rgba(255, 255, 255, 0.06)' }} />
                  )
                )}
                <List disablePadding>
                  {itens.map((item) => {
                    const Icone = item.icone
                    const selected = itemAtivo(loc.pathname, item)
                    const button = (
                      <ListItemButton
                        key={item.para}
                        component={RouterLink}
                        to={item.para}
                        selected={selected}
                        onClick={() => setMobileOpen(false)}
                        sx={{
                          position: 'relative',
                          borderRadius: '12px',
                          mb: 0.5,
                          px: compact ? 1 : 1.5,
                          py: 0.95,
                          justifyContent: compact ? 'center' : 'flex-start',
                          color: selected ? '#F1F5F9' : '#94A3B8',
                          transition: 'background-color 150ms ease, color 150ms ease',
                          '&::before': selected
                            ? {
                                content: '""',
                                position: 'absolute',
                                left: 0,
                                top: '18%',
                                bottom: '18%',
                                width: 3,
                                borderRadius: 4,
                                bgcolor: '#38BDF8',
                                boxShadow: '0 0 10px rgba(56, 189, 248, 0.7)',
                              }
                            : undefined,
                          '&:hover': {
                            bgcolor: selected
                              ? 'rgba(56, 189, 248, 0.16)'
                              : 'rgba(255, 255, 255, 0.05)',
                            color: '#F1F5F9',
                          },
                          '&.Mui-selected': {
                            bgcolor: 'rgba(56, 189, 248, 0.12)',
                            color: '#F1F5F9',
                            '&:hover': {
                              bgcolor: 'rgba(56, 189, 248, 0.18)',
                            },
                          },
                        }}
                      >
                        <ListItemIcon
                          sx={{
                            color: selected ? '#38BDF8' : '#94A3B8',
                            minWidth: compact ? 'auto' : 34,
                            justifyContent: 'center',
                          }}
                        >
                          <Icone fontSize="small" />
                        </ListItemIcon>
                        {!compact && (
                          <ListItemText
                            primary={item.rotulo}
                            slotProps={{
                              primary: {
                                variant: 'body2',
                                sx: { fontWeight: selected ? 600 : 500 },
                              },
                            }}
                          />
                        )}
                      </ListItemButton>
                    )

                    if (compact) {
                      return (
                        <Tooltip key={item.para} title={item.rotulo} placement="right">
                          {button}
                        </Tooltip>
                      )
                    }
                    return button
                  })}
                </List>
              </Box>
            )
          })}
        </List>

        <Divider sx={{ borderColor: 'rgba(255, 255, 255, 0.07)' }} />

        <Box sx={{ p: compact ? 1.25 : 2 }}>
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: compact ? 'center' : 'flex-start',
              gap: 1.25,
            }}
          >
            <Tooltip
              title={
                compact
                  ? `${usuario?.nome_completo ?? ''}${papelLabel ? ` · ${papelLabel}` : ''}`
                  : ''
              }
              placement="right"
              disableHoverListener={!compact}
            >
              <Avatar
                sx={{
                  width: 38,
                  height: 38,
                  background: 'linear-gradient(135deg, #0284C7 0%, #1E40AF 100%)',
                  color: '#FFFFFF',
                  fontSize: '0.8125rem',
                  fontWeight: 700,
                  flexShrink: 0,
                  border: '1.5px solid rgba(56, 189, 248, 0.5)',
                  boxShadow: '0 0 12px rgba(56, 189, 248, 0.24)',
                }}
              >
                {extrairIniciais(usuario?.nome_completo)}
              </Avatar>
            </Tooltip>
            {!compact && (
              <Box sx={{ minWidth: 0, flex: 1 }}>
                <Typography
                  variant="body2"
                  noWrap
                  title={usuario?.nome_completo}
                  sx={{ color: '#F1F5F9', fontWeight: 600, lineHeight: 1.3 }}
                >
                  {usuario?.nome_completo}
                </Typography>
                <Typography
                  variant="caption"
                  noWrap
                  title={usuario?.cargo_funcional ?? papelLabel}
                  sx={{ color: '#94A3B8', display: 'block', lineHeight: 1.3 }}
                >
                  {papelLabel}
                  {usuario?.cargo_funcional ? ` · ${usuario.cargo_funcional}` : ''}
                </Typography>
              </Box>
            )}
          </Box>
          <Box
            sx={{
              display: 'flex',
              flexDirection: compact ? 'column' : 'row',
              alignItems: 'center',
              justifyContent: compact ? 'center' : 'flex-end',
              gap: 0.5,
              mt: 1.25,
            }}
          >
            <Tooltip title="Alterar senha" placement={compact ? 'right' : 'top'}>
              <IconButton
                component={RouterLink}
                to="/perfil/senha"
                onClick={() => setMobileOpen(false)}
                aria-label="Alterar senha"
                size="small"
                sx={{
                  color: '#94A3B8',
                  '&:hover': { bgcolor: 'rgba(56, 189, 248, 0.12)', color: '#F1F5F9' },
                }}
              >
                <KeyOutlinedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Sair" placement={compact ? 'right' : 'top'}>
              <IconButton
                onClick={logout}
                aria-label="Sair"
                size="small"
                sx={{
                  color: '#94A3B8',
                  '&:hover': { bgcolor: 'rgba(248, 113, 113, 0.16)', color: '#FCA5A5' },
                }}
              >
                <LogoutOutlinedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>
      </Box>
    )
  }

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh', bgcolor: 'background.default' }}>
      <Box
        component="nav"
        aria-label="Navegação principal"
        sx={{
          width: { lg: desktopSidebarWidth + SIDEBAR_MARGIN_PX },
          flexShrink: { lg: 0 },
          transition: 'width 200ms ease',
        }}
      >
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={() => setMobileOpen(false)}
          ModalProps={{ keepMounted: true }}
          sx={{
            display: { xs: 'block', lg: 'none' },
            '& .MuiDrawer-paper': {
              width: SIDEBAR_WIDTH_PX,
              boxSizing: 'border-box',
              bgcolor: '#121722',
              borderRight: '1px solid rgba(255, 255, 255, 0.08)',
              borderRadius: '0 20px 20px 0',
            },
          }}
        >
          {renderDrawerContent(false, false)}
        </Drawer>
        <Drawer
          variant="permanent"
          open
          sx={{
            display: { xs: 'none', lg: 'block' },
            '& .MuiDrawer-paper': {
              width: desktopSidebarWidth,
              boxSizing: 'border-box',
              bgcolor: '#121722',
              border: '1px solid rgba(255, 255, 255, 0.07)',
              borderRadius: '20px',
              top: SIDEBAR_MARGIN_PX,
              left: SIDEBAR_MARGIN_PX,
              bottom: SIDEBAR_MARGIN_PX,
              height: `calc(100vh - ${SIDEBAR_MARGIN_PX * 2}px)`,
              boxShadow: '0 12px 32px rgba(0, 0, 0, 0.36)',
              transition: 'width 200ms ease',
              overflowX: 'hidden',
            },
          }}
        >
          {renderDrawerContent(railMode, true)}
        </Drawer>
      </Box>

      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        <Box
          component="header"
          sx={{
            height: 60,
            bgcolor: 'rgba(11, 14, 20, 0.75)',
            backdropFilter: 'blur(12px)',
            borderBottom: '1px solid rgba(255, 255, 255, 0.06)',
            px: { xs: 2, sm: 3, lg: 4 },
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 2,
            position: 'sticky',
            top: 0,
            zIndex: (theme) => theme.zIndex.appBar,
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, minWidth: 0 }}>
            <IconButton
              aria-label="Abrir menu de navegação"
              onClick={() => setMobileOpen(true)}
              edge="start"
              sx={{ display: { xs: 'inline-flex', lg: 'none' }, color: 'text.primary' }}
            >
              <MenuOutlinedIcon />
            </IconButton>

            <Breadcrumbs
              aria-label="Localização atual"
              separator={
                <NavigateNextOutlinedIcon fontSize="small" sx={{ color: 'text.disabled' }} />
              }
              sx={{
                '& .MuiBreadcrumbs-ol': { flexWrap: 'nowrap' },
                '& .MuiBreadcrumbs-li': { minWidth: 0 },
              }}
            >
              {breadcrumbs.map((crumb, idx) => {
                const isLast = idx === breadcrumbs.length - 1
                if (isLast || !crumb.to) {
                  return (
                    <Typography
                      key={`${crumb.label}-${idx}`}
                      variant="body2"
                      noWrap
                      sx={{
                        color: isLast ? 'text.primary' : 'text.secondary',
                        fontWeight: isLast ? 600 : 500,
                      }}
                    >
                      {crumb.label}
                    </Typography>
                  )
                }
                return (
                  <Link
                    key={`${crumb.label}-${idx}`}
                    component={RouterLink}
                    to={crumb.to}
                    underline="hover"
                    variant="body2"
                    sx={{
                      color: 'text.secondary',
                      fontWeight: 500,
                      whiteSpace: 'nowrap',
                      '&:hover': { color: 'primary.light' },
                    }}
                  >
                    {crumb.label}
                  </Link>
                )
              })}
            </Breadcrumbs>
          </Box>

          {papelLabel && (
            <Box sx={{ flexShrink: 0, display: { xs: 'none', sm: 'block' } }}>
              <SemanticStatusBadge label={papelLabel} tone="info" size="sm" />
            </Box>
          )}
        </Box>

        <Box
          component="main"
          sx={{
            flex: 1,
            width: '100%',
            maxWidth: 1360,
            mx: 'auto',
            px: { xs: 2, sm: 3, lg: 4 },
            py: 3,
          }}
        >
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
    </Box>
  )
}
