import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import Paper from '@mui/material/Paper'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { Link as RouterLink, useParams } from 'react-router-dom'
import { obterAuditoria } from '../api/auditorias'
import { useAuth } from '../auth/useAuth'
import { AppShell } from '../components/AppShell'
import { StatusAuditoriaBadge } from '../components/StatusAuditoriaBadge'
import { formatarData } from '../utils/formatacao'

export function AuditoriaDetalhePage() {
  const { id } = useParams()
  const auditoriaId = Number(id)
  const idInvalido = !Number.isFinite(auditoriaId) || auditoriaId <= 0
  const { token } = useAuth()

  const detalhe = useQuery({
    queryKey: ['auditoria', auditoriaId],
    queryFn: () => obterAuditoria(token!, auditoriaId),
    enabled: !!token && !idInvalido,
  })

  if (idInvalido) {
    return (
      <AppShell>
        <Alert severity="warning">Identificador de auditoria inválido.</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Voltar ao painel
        </Button>
      </AppShell>
    )
  }

  if (detalhe.isLoading) {
    return (
      <Box sx={{ display: 'grid', placeItems: 'center', minHeight: '50vh' }}>
        <CircularProgress />
      </Box>
    )
  }

  if (detalhe.error || !detalhe.data) {
    return (
      <AppShell>
        <Alert severity="error">Não foi possível carregar esta auditoria.</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Voltar ao painel
        </Button>
      </AppShell>
    )
  }

  const a = detalhe.data

  return (
    <AppShell>
      <Button component={RouterLink} to="/" size="small" sx={{ mb: 2 }}>
        ← Voltar ao painel
      </Button>
      <Box
        sx={{
          display: 'flex',
          flexDirection: { xs: 'column', sm: 'row' },
          gap: 2,
          alignItems: { sm: 'center' },
          mb: 3,
        }}
      >
        <Typography variant="h4" component="h1" sx={{ flex: 1 }}>
          Relatório {a.codigo_relatorio}
        </Typography>
        <StatusAuditoriaBadge status={a.status} />
      </Box>
      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Typography variant="body2" color="text.secondary">
          Filial: {a.filial_nome} · Categoria: {a.categoria_nome}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Responsável: {a.realizado_por_nome} · Início: {formatarData(a.data_inicio)}
        </Typography>
        {a.notas_revisao && (
          <Typography variant="body2" sx={{ mt: 1 }}>
            Notas da revisão: {a.notas_revisao}
          </Typography>
        )}
      </Paper>
      <Typography variant="h6" sx={{ mb: 1 }}>
        Atividades ({a.atividades.length})
      </Typography>
      {a.atividades.length === 0 ? (
        <Alert severity="info">Nenhuma atividade cadastrada ainda.</Alert>
      ) : (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Descrição</TableCell>
              <TableCell>Situação</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {a.atividades.map((at) => (
              <TableRow key={at.id}>
                <TableCell>{at.atividade_desc}</TableCell>
                <TableCell>{at.situacao.replaceAll('_', ' ')}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </AppShell>
  )
}