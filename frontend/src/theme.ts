import { alpha, createTheme } from '@mui/material/styles'

export const SIDEBAR_WIDTH_PX = 248

export const tokenColors = {
  primaryMain: '#1E40AF',
  infoMain: '#2563EB',
  infoDark: '#1D4ED8',
  warningMain: '#D97706',
  warningDark: '#92400E',
  successMain: '#059669',
  successDark: '#065F46',
  neutralDark: '#334155',
} as const

export const theme = createTheme({
  palette: {
    mode: 'light',
    primary: { main: tokenColors.primaryMain },
    background: { default: '#F8FAFC', paper: '#FFFFFF' },
    text: { primary: '#0F172A', secondary: '#475569' },
    success: { main: tokenColors.successMain, dark: tokenColors.successDark },
    warning: { main: tokenColors.warningMain, dark: tokenColors.warningDark },
    info: { main: tokenColors.infoMain, dark: tokenColors.infoDark },
  },
  typography: {
    fontFamily: '"Inter", system-ui, sans-serif',
    button: { textTransform: 'none', fontWeight: 600 },
  },
  shape: { borderRadius: 8 },
  components: {
    MuiDrawer: {
      styleOverrides: {
        paper: { backgroundColor: '#0F172A', color: '#F8FAFC' },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          '&.Mui-selected': { backgroundColor: alpha(tokenColors.primaryMain, 0.28) },
        },
      },
    },
  },
})