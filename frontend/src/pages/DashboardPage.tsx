import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import CardContent from '@mui/material/CardContent'
import CircularProgress from '@mui/material/CircularProgress'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { fetchDashboardResumo, listarAuditorias } from '../api/auditorias'
import { useAuth } from '../auth/useAuth'
import { AppShell } from '../components/AppShell'
import { StatusAuditoriaBadge } from '../components/StatusAuditoriaBadge'
import type { DashboardResumo, StatusAuditoria } from '../types/api'
import { formatarData, formatarInteiro } from '../utils/formatacao'
import { metaStatusAuditoria } from '../utils/statusAuditoria'

type Filtro = StatusAuditoria | 'TODOS'

const KPI: { k: Filtro; t: string; c: keyof DashboardResumo | null }[] = [
  { k: 'TODOS', t: 'Total', c: 'total' },
  { k: 'EM_ELABORACAO', t: 'Em elaboração', c: 'em_elaboracao' },
  { k: 'PENDENTE_REVISAO', t: 'Pendente', c: 'pendente_revisao' },
  { k: 'APROVADO', t: 'Aprovados', c: 'aprovado' },
  { k: 'CONCLUIDO', t: 'Concluídos', c: 'concluido' },
]

export function DashboardPage() {
  const { token } = useAuth()
  const [filtro, setFiltro] = useState<Filtro>('TODOS')
  const resumo = useQuery({ queryKey: ['resumo'], queryFn: () => fetchDashboardResumo(token!), enabled: !!token })
  const lista = useQuery({
    queryKey: ['lista', filtro],
    queryFn: () => listarAuditorias(token!, 1, filtro === 'TODOS' ? null : filtro),
    enabled: !!token,
  })

  if (resumo.isLoading || lista.isLoading) {
    return <Box sx={{ display: 'grid', placeItems: 'center', minHeight: '50vh' }}><CircularProgress /></Box>
  }

  return (
    <AppShell>
      <Typography variant="h4" component="h1" sx={{ mb: 3 }}>Auditorias</Typography>
      {(resumo.error || lista.error) && <Alert severity="error" sx={{ mb: 2 }}>Falha ao carregar dados.</Alert>}
      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', md: 'repeat(5, 1fr)' }, mb: 3 }}>
        {KPI.map(({ k, t, c }) => (
          <Card key={k} variant="outlined">
            <CardActionArea onClick={() => setFiltro(k)}>
              <CardContent>
                <Typography variant="body2" color="text.secondary">{t}</Typography>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>{formatarInteiro(c && resumo.data ? resumo.data[c] : 0)}</Typography>
              </CardContent>
            </CardActionArea>
          </Card>
        ))}
      </Box>
      {filtro !== 'TODOS' && (
        <Button size="small" onClick={() => setFiltro('TODOS')}>Limpar filtro ({metaStatusAuditoria(filtro).rotulo})</Button>
      )}
      <Table size="small" sx={{ mt: 2 }}>
        <TableHead>
          <TableRow>
            <TableCell>Relatório</TableCell>
            <TableCell>Filial</TableCell>
            <TableCell>Categoria</TableCell>
            <TableCell>Responsável</TableCell>
            <TableCell>Início</TableCell>
            <TableCell>Status</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {(lista.data?.items ?? []).map((a) => (
            <TableRow key={a.id}>
              <TableCell>{a.codigo_relatorio}</TableCell>
              <TableCell>{a.filial_nome}</TableCell>
              <TableCell>{a.categoria_nome}</TableCell>
              <TableCell>{a.realizado_por_nome}</TableCell>
              <TableCell>{formatarData(a.data_inicio)}</TableCell>
              <TableCell><StatusAuditoriaBadge status={a.status} /></TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </AppShell>
  )
}