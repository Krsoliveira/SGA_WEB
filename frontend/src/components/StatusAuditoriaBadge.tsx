import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import type { StatusAuditoria } from '../types/api'
import { fundoBadgeStatus, metaStatusAuditoria } from '../utils/statusAuditoria'

export function StatusAuditoriaBadge({ status }: { status: StatusAuditoria }) {
  const m = metaStatusAuditoria(status)
  return (
    <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.75, px: 1, borderRadius: 1, bgcolor: fundoBadgeStatus(status) }}>
      <Box component="span" aria-hidden sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: m.cor }} />
      <Typography variant="body2" sx={{ color: m.corTexto, fontWeight: 600 }}>{m.rotulo}</Typography>
    </Box>
  )
}