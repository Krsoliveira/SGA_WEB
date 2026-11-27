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
    primary: { main: tokenColors.primaryMain, dark: '#1E3A8A', light: '#DBEAFE' },
    secondary: { main: '#0F766E' },
    background: { default: '#F8FAFC', paper: '#FFFFFF' },
    text: { primary: '#0F172A', secondary: '#475569' },
    divider: 'rgba(15, 23, 42, 0.10)',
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
    MuiPaper: {
      defaultProps: {
        elevation: 0,
        variant: 'outlined',
      },
      styleOverrides: {
        root: {
          borderColor: 'rgba(15, 23, 42, 0.10)',
        },
      },
    },
    MuiTableHead: {
      styleOverrides: {
        root: {
          backgroundColor: '#F8FAFC',
          '& .MuiTableCell-head': {
            fontWeight: 600,
            color: '#334155',
            borderBottomColor: 'rgba(15, 23, 42, 0.10)',
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderBottomColor: 'rgba(15, 23, 42, 0.08)',
          paddingTop: 10,
          paddingBottom: 10,
        },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: { backgroundColor: '#0F172A', color: '#F8FAFC', borderRight: 'none' },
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