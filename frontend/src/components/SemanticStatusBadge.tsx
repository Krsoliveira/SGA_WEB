import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import type { ReactNode } from 'react'

export type SemanticBadgeTone = 'info' | 'warning' | 'success' | 'error' | 'neutral'

const TONE_MAP: Record<
  SemanticBadgeTone,
  { bg: string; dot: string; text: string; border: string }
> = {
  info: {
    bg: 'rgba(56, 189, 248, 0.15)',
    dot: '#38BDF8',
    text: '#7DD3FC',
    border: 'rgba(56, 189, 248, 0.24)',
  },
  warning: {
    bg: 'rgba(245, 158, 11, 0.15)',
    dot: '#F59E0B',
    text: '#FCD34D',
    border: 'rgba(245, 158, 11, 0.24)',
  },
  success: {
    bg: 'rgba(16, 185, 129, 0.15)',
    dot: '#10B981',
    text: '#6EE7B7',
    border: 'rgba(16, 185, 129, 0.24)',
  },
  error: {
    bg: 'rgba(248, 113, 113, 0.15)',
    dot: '#F87171',
    text: '#FCA5A5',
    border: 'rgba(248, 113, 113, 0.24)',
  },
  neutral: {
    bg: 'rgba(148, 163, 184, 0.14)',
    dot: '#94A3B8',
    text: '#CBD5E1',
    border: 'rgba(148, 163, 184, 0.22)',
  },
}

export interface SemanticStatusBadgeProps {
  label: string
  tone: SemanticBadgeTone
  icon?: ReactNode
  size?: 'sm' | 'md'
}

export function SemanticStatusBadge({
  label,
  tone,
  icon,
  size = 'md',
}: SemanticStatusBadgeProps) {
  const colors = TONE_MAP[tone]
  const isSm = size === 'sm'

  return (
    <Box
      component="span"
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: isSm ? 0.5 : 0.75,
        px: isSm ? 0.875 : 1.25,
        py: isSm ? 0.25 : 0.375,
        borderRadius: 1.5,
        bgcolor: colors.bg,
        border: `1px solid ${colors.border}`,
        verticalAlign: 'middle',
        whiteSpace: 'nowrap',
      }}
    >
      {icon ? (
        <Box
          component="span"
          aria-hidden
          sx={{
            display: 'inline-flex',
            alignItems: 'center',
            color: colors.dot,
            '& > svg': { fontSize: isSm ? 14 : 16 },
          }}
        >
          {icon}
        </Box>
      ) : (
        <Box
          component="span"
          aria-hidden
          sx={{
            width: isSm ? 6 : 8,
            height: isSm ? 6 : 8,
            borderRadius: '50%',
            bgcolor: colors.dot,
            flexShrink: 0,
          }}
        />
      )}
      <Typography
        component="span"
        variant={isSm ? 'caption' : 'body2'}
        sx={{
          color: colors.text,
          fontWeight: 600,
          lineHeight: 1.3,
        }}
      >
        {label}
      </Typography>
    </Box>
  )
}
