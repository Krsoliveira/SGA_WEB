import { createTheme } from '@mui/material/styles'

export const SIDEBAR_WIDTH_PX = 236
export const SIDEBAR_RAIL_WIDTH_PX = 78

export const tokenColors = {
  primaryMain: '#38BDF8',
  primaryDark: '#0284C7',
  primaryLight: '#7DD3FC',
  secondaryMain: '#818CF8',
  secondaryDark: '#4F46E5',
  secondaryLight: '#A5B4FC',
  infoMain: '#38BDF8',
  infoDark: '#7DD3FC',
  warningMain: '#F59E0B',
  warningDark: '#FCD34D',
  successMain: '#10B981',
  successDark: '#6EE7B7',
  errorMain: '#F87171',
  errorDark: '#FCA5A5',
  errorLight: '#FCA5A5',
  neutralDark: '#CBD5E1',
  sidebarBg: '#121722',
  bgDefault: '#0B0E14',
  bgPaper: '#141923',
  surfaceSubtle: '#0F131C',
  surfaceElevated: '#181F2E',
  borderSubtle: 'rgba(255, 255, 255, 0.08)',
} as const

export const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#38BDF8',
      dark: '#0284C7',
      light: '#7DD3FC',
      contrastText: '#081018',
    },
    secondary: {
      main: '#818CF8',
      dark: '#4F46E5',
      light: '#A5B4FC',
    },
    success: {
      main: '#10B981',
      dark: '#059669',
      light: '#6EE7B7',
    },
    warning: {
      main: '#F59E0B',
      dark: '#D97706',
      light: '#FCD34D',
    },
    error: {
      main: '#F87171',
      dark: '#DC2626',
      light: '#FCA5A5',
    },
    info: {
      main: '#38BDF8',
      dark: '#0284C7',
      light: '#7DD3FC',
    },
    background: {
      default: '#0B0E14',
      paper: '#141923',
    },
    text: {
      primary: '#F1F5F9',
      secondary: '#94A3B8',
      disabled: '#64748B',
    },
    divider: 'rgba(255, 255, 255, 0.08)',
  },
  typography: {
    fontFamily: '"Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    h4: {
      fontSize: '1.625rem',
      fontWeight: 700,
      letterSpacing: '-0.02em',
      lineHeight: 1.25,
    },
    h5: {
      fontSize: '1.25rem',
      fontWeight: 700,
      letterSpacing: '-0.01em',
      lineHeight: 1.3,
    },
    h6: {
      fontSize: '1rem',
      fontWeight: 600,
      lineHeight: 1.4,
    },
    overline: {
      fontSize: '0.6875rem',
      fontWeight: 700,
      letterSpacing: '0.06em',
      lineHeight: 1.4,
    },
    button: { textTransform: 'none', fontWeight: 600 },
  },
  shape: { borderRadius: 12 },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        html: {
          colorScheme: 'dark',
        },
        body: {
          backgroundColor: '#0B0E14',
          backgroundImage:
            'radial-gradient(ellipse 80% 50% at 20% -10%, rgba(56, 189, 248, 0.09), transparent 60%)',
          backgroundAttachment: 'fixed',
          color: '#F1F5F9',
        },
        'select option': {
          backgroundColor: '#141923',
          color: '#F1F5F9',
        },
      },
    },
    MuiCard: {
      defaultProps: {
        elevation: 0,
      },
      styleOverrides: {
        root: {
          backgroundImage: 'none',
          backgroundColor: '#141923',
          borderRadius: 20,
          border: '1px solid rgba(255, 255, 255, 0.07)',
          boxShadow: '0 8px 30px rgba(0, 0, 0, 0.28)',
        },
      },
    },
    MuiPaper: {
      defaultProps: {
        elevation: 0,
        variant: 'outlined',
      },
      styleOverrides: {
        root: {
          backgroundImage: 'none',
          backgroundColor: '#141923',
          borderRadius: 16,
        },
        outlined: {
          border: '1px solid rgba(255, 255, 255, 0.07)',
        },
      },
    },
    MuiButton: {
      defaultProps: {
        disableElevation: true,
      },
      styleOverrides: {
        root: {
          textTransform: 'none',
          fontWeight: 600,
          borderRadius: 10,
          transition:
            'background-color 150ms ease, border-color 150ms ease, box-shadow 150ms ease, color 150ms ease, transform 150ms ease',
          '&.Mui-focusVisible': {
            outline: '2px solid #38BDF8',
            outlineOffset: 2,
          },
        },
      },
      variants: [
        {
          props: { variant: 'contained', color: 'primary' },
          style: {
            background: 'linear-gradient(135deg, #38BDF8 0%, #2563EB 100%)',
            color: '#FFFFFF',
            '&:hover': {
              background: 'linear-gradient(135deg, #56CCF9 0%, #1D4ED8 100%)',
              boxShadow: '0 6px 20px rgba(56, 189, 248, 0.28)',
            },
            '&.Mui-disabled': {
              background: 'rgba(148, 163, 184, 0.16)',
              color: '#64748B',
            },
          },
        },
      ],
    },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          backgroundColor: 'rgba(15, 20, 30, 0.85)',
          borderRadius: 12,
          '& .MuiOutlinedInput-notchedOutline': {
            borderColor: 'rgba(255, 255, 255, 0.10)',
          },
          '&:hover .MuiOutlinedInput-notchedOutline': {
            borderColor: 'rgba(255, 255, 255, 0.22)',
          },
          '&.Mui-focused .MuiOutlinedInput-notchedOutline': {
            borderColor: '#38BDF8',
          },
        },
      },
    },
    MuiTableHead: {
      styleOverrides: {
        root: {
          backgroundColor: '#101520',
          '& .MuiTableCell-head': {
            backgroundColor: '#101520',
            color: '#94A3B8',
            fontSize: '0.75rem',
            fontWeight: 700,
            textTransform: 'uppercase',
            letterSpacing: '0.04em',
            borderBottomColor: 'rgba(255, 255, 255, 0.06)',
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderBottomColor: 'rgba(255, 255, 255, 0.06)',
          paddingTop: 10,
          paddingBottom: 10,
        },
      },
    },
    MuiTableRow: {
      styleOverrides: {
        root: {
          '.MuiTableBody-root &:hover': {
            backgroundColor: 'rgba(56, 189, 248, 0.05)',
          },
        },
      },
    },
    MuiDialog: {
      styleOverrides: {
        paper: {
          backgroundImage: 'none',
          backgroundColor: '#141923',
          borderRadius: 20,
          border: '1px solid rgba(255, 255, 255, 0.10)',
        },
      },
    },
    MuiMenu: {
      styleOverrides: {
        paper: {
          backgroundImage: 'none',
          backgroundColor: '#181F2E',
          border: '1px solid rgba(255, 255, 255, 0.10)',
          borderRadius: 12,
        },
      },
    },
    MuiPopover: {
      styleOverrides: {
        paper: {
          backgroundImage: 'none',
          backgroundColor: '#181F2E',
          border: '1px solid rgba(255, 255, 255, 0.10)',
          borderRadius: 12,
        },
      },
    },
    MuiTooltip: {
      styleOverrides: {
        tooltip: {
          backgroundColor: '#181F2E',
          color: '#F1F5F9',
          border: '1px solid rgba(255, 255, 255, 0.10)',
          borderRadius: 8,
          fontSize: '0.75rem',
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: {
          borderRadius: 12,
        },
      },
    },
    MuiTabs: {
      styleOverrides: {
        indicator: {
          height: 2.5,
          borderRadius: '2px 2px 0 0',
        },
      },
    },
    MuiTab: {
      styleOverrides: {
        root: {
          textTransform: 'none',
          fontWeight: 600,
        },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: {
          backgroundImage: 'none',
          backgroundColor: '#121722',
          color: '#F1F5F9',
          borderRight: 'none',
        },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          '&.Mui-selected': {
            backgroundColor: 'rgba(56, 189, 248, 0.12)',
          },
        },
      },
    },
  },
})
