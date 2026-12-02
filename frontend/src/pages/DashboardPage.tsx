import AccountBalanceWalletOutlinedIcon from '@mui/icons-material/AccountBalanceWalletOutlined'
import AddIcon from '@mui/icons-material/Add'
import PendingActionsOutlinedIcon from '@mui/icons-material/PendingActionsOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import CardContent from '@mui/material/CardContent'
import CircularProgress from '@mui/material/CircularProgress'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TablePagination from '@mui/material/TablePagination'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { useCallback, useState } from 'react'
import { Link as RouterLink, useNavigate } from 'react-router-dom'
import { fetchDashboardResumo, listarAuditorias } from '../api/auditorias'
import { listarCategoriasAtivas, listarFiliaisAtivas } from '../api/cadastros'
import { useAuth } from '../auth/useAuth'
import { AppShell } from '../components/AppShell'
import { NovaAuditoriaDialog } from '../components/NovaAuditoriaDialog'
import { StatusAuditoriaBadge } from '../components/StatusAuditoriaBadge'
import type { StatusAuditoria } from '../types/api'
import { TAMANHO_PAGINA_AUDITORIAS } from '../utils/auditoriasQuery'
import { formatarData, formatarInteiro, formatarMoedaBrl, formatarNota } from '../utils/formatacao'
import { metaStatusAuditoria } from '../utils/statusAuditoria'

type FiltroStatus = StatusAuditoria | 'TODOS'
type ChaveKpiStatus = 'total' | 'em_elaboracao' | 'pendente_revisao' | 'aprovado' | 'concluido'

const KPI: { k: FiltroStatus; t: string; c: ChaveKpiStatus }[] = [
  { k: 'TODOS', t: 'Total', c: 'total' },
  { k: 'EM_ELABORACAO', t: 'Em elaboração', c: 'em_elaboracao' },
  { k: 'PENDENTE_REVISAO', t: 'Pendente', c: 'pendente_revisao' },
  { k: 'APROVADO', t: 'Aprovados', c: 'aprovado' },
  { k: 'CONCLUIDO', t: 'Concluídos', c: 'concluido' },
]

export function DashboardPage() {
  const { token } = useAuth()
  const navigate = useNavigate()
  const [filtroStatus, setFiltroStatus] = useState<FiltroStatus>('TODOS')
  const [page, setPage] = useState(0)
  const [filialId, setFilialId] = useState<number | ''>('')
  const [categoriaId, setCategoriaId] = useState<number | ''>('')
  const [buscaRascunho, setBuscaRascunho] = useState('')
  const [busca, setBusca] = useState('')
  const [dialogNova, setDialogNova] = useState(false)

  const resumo = useQuery({
    queryKey: ['resumo'],
    queryFn: () => fetchDashboardResumo(token!),
    enabled: !!token,
  })

  const filiais = useQuery({
    queryKey: ['filiais', 'ativas'],
    queryFn: () => listarFiliaisAtivas(token!),
    enabled: !!token,
  })
  const categorias = useQuery({
    queryKey: ['categorias', 'ativas'],
    queryFn: () => listarCategoriasAtivas(token!),
    enabled: !!token,
  })

  const lista = useQuery({
    queryKey: [
      'lista',
      page,
      filtroStatus,
      filialId,
      categoriaId,
      busca,
    ],
    queryFn: () =>
      listarAuditorias(token!, {
        page: page + 1,
        size: TAMANHO_PAGINA_AUDITORIAS,
        status: filtroStatus === 'TODOS' ? null : filtroStatus,
        filial_id: filialId === '' ? null : filialId,
        categoria_id: categoriaId === '' ? null : categoriaId,
        busca: busca || null,
      }),
    enabled: !!token,
  })

  const aplicarBusca = useCallback(() => {
    setBusca(buscaRascunho)
    setPage(0)
  }, [buscaRascunho])

  const limparFiltros = () => {
    setFiltroStatus('TODOS')
    setFilialId('')
    setCategoriaId('')
    setBuscaRascunho('')
    setBusca('')
    setPage(0)
  }

  const temFiltroAvancado =
    filtroStatus !== 'TODOS' || filialId !== '' || categoriaId !== '' || busca !== ''

  const carregandoInicial =
    resumo.isLoading || lista.isLoading || filiais.isLoading || categorias.isLoading

  if (carregandoInicial && !lista.data && !resumo.data) {
    return (
      <Box sx={{ display: 'grid', placeItems: 'center', minHeight: '50vh' }}>
        <CircularProgress />
      </Box>
    )
  }

  const itens = lista.data?.items ?? []
  const total = lista.data?.total ?? 0

  return (
    <AppShell>
      <Box
        sx={{
          display: 'flex',
          flexDirection: { xs: 'column', sm: 'row' },
          alignItems: { sm: 'center' },
          justifyContent: 'space-between',
          gap: 2,
          mb: 3,
        }}
      >
        <Typography variant="h4" component="h1">
          Auditorias
        </Typography>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setDialogNova(true)}>
          Nova auditoria
        </Button>
      </Box>

      {(resumo.error || lista.error) && (
        <Alert severity="error" sx={{ mb: 2 }}>
          Falha ao carregar dados do painel.
        </Alert>
      )}

      <Box
        sx={{
          display: 'grid',
          gap: 2,
          gridTemplateColumns: { xs: '1fr', md: 'repeat(5, 1fr)' },
          mb: 3,
        }}
      >
        {KPI.map(({ k, t, c }) => (
          <Card
            key={k}
            variant="outlined"
            sx={{
              outline: filtroStatus === k ? (theme) => `2px solid ${theme.palette.primary.main}` : undefined,
            }}
          >
            <CardActionArea
              onClick={() => {
                setFiltroStatus(k)
                setPage(0)
              }}
            >
              <CardContent>
                <Typography variant="body2" color="text.secondary">
                  {t}
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>
                  {formatarInteiro(resumo.data ? resumo.data[c] : 0)}
                </Typography>
              </CardContent>
            </CardActionArea>
          </Card>
        ))}
      </Box>

      <Box
        sx={{
          display: 'grid',
          gap: 2,
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)' },
          mb: 3,
        }}
      >
        <Card variant="outlined">
          <CardActionArea onClick={() => navigate('/gestao/pendencias')}>
            <CardContent sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 2 }}>
              <Box>
                <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 600 }}>
                  Pendências em aberto
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>
                  {formatarInteiro(resumo.data?.pendencias_abertas ?? 0)}
                </Typography>
              </Box>
              <PendingActionsOutlinedIcon color="warning" fontSize="large" />
            </CardContent>
          </CardActionArea>
        </Card>
        <Card variant="outlined">
          <CardActionArea onClick={() => navigate('/gestao/pendencias?aba=recuperacoes')}>
            <CardContent sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 2 }}>
              <Box>
                <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 600 }}>
                  Total recuperado
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>
                  {formatarMoedaBrl(resumo.data?.total_recuperado ?? 0)}
                </Typography>
              </Box>
              <AccountBalanceWalletOutlinedIcon color="success" fontSize="large" />
            </CardContent>
          </CardActionArea>
        </Card>
      </Box>

      <Paper sx={{ overflow: 'hidden' }}>
        <Box
          sx={{
            p: 2,
            display: 'flex',
            flexDirection: { xs: 'column', md: 'row' },
            flexWrap: 'wrap',
            alignItems: { md: 'center' },
            gap: 2,
          }}
        >
          <TextField
            select
            label="Filial"
            size="small"
            value={filialId}
            onChange={(e) => {
              setFilialId(e.target.value === '' ? '' : Number(e.target.value))
              setPage(0)
            }}
            sx={{ minWidth: 200 }}
          >
            <MenuItem value="">Todas</MenuItem>
            {(filiais.data?.items ?? []).map((f) => (
              <MenuItem key={f.id} value={f.id}>
                {f.nome}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            select
            label="Categoria"
            size="small"
            value={categoriaId}
            onChange={(e) => {
              setCategoriaId(e.target.value === '' ? '' : Number(e.target.value))
              setPage(0)
            }}
            sx={{ minWidth: 200 }}
          >
            <MenuItem value="">Todas</MenuItem>
            {(categorias.data?.items ?? []).map((c) => (
              <MenuItem key={c.id} value={c.id}>
                {c.nome}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            label="Buscar relatório"
            size="small"
            value={buscaRascunho}
            onChange={(e) => setBuscaRascunho(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') aplicarBusca()
            }}
            placeholder="Código, filial, categoria…"
            sx={{ flex: 1, minWidth: 220 }}
          />
          <Button variant="outlined" onClick={aplicarBusca} sx={{ height: 40, px: 2.5 }}>
            Buscar
          </Button>
          {temFiltroAvancado && (
            <Button size="small" onClick={limparFiltros} sx={{ height: 40 }}>
              Limpar filtros
              {filtroStatus !== 'TODOS' ? ` (${metaStatusAuditoria(filtroStatus).rotulo})` : ''}
            </Button>
          )}
        </Box>

        <Divider />

        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Relatório</TableCell>
                <TableCell>Filial</TableCell>
                <TableCell>Categoria</TableCell>
                <TableCell>Responsável</TableCell>
                <TableCell>Início</TableCell>
                <TableCell align="right">Nota</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {lista.isFetching && itens.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} align="center" sx={{ py: 4 }}>
                    <CircularProgress size={24} />
                  </TableCell>
                </TableRow>
              ) : itens.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7}>
                    <Alert severity="info" sx={{ my: 1 }}>
                      Nenhuma auditoria encontrada com os filtros atuais.
                    </Alert>
                  </TableCell>
                </TableRow>
              ) : (
                itens.map((a) => (
                  <TableRow
                    key={a.id}
                    hover
                    sx={{ cursor: 'pointer' }}
                    onClick={() => navigate(`/auditorias/${a.id}`)}
                  >
                    <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                      <RouterLink
                        to={`/auditorias/${a.id}`}
                        onClick={(e) => e.stopPropagation()}
                        style={{ color: 'inherit', fontWeight: 600 }}
                      >
                        {a.codigo_relatorio}
                      </RouterLink>
                    </TableCell>
                    <TableCell>{a.filial_nome}</TableCell>
                    <TableCell>{a.categoria_nome}</TableCell>
                    <TableCell>{a.realizado_por_nome}</TableCell>
                    <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                      {formatarData(a.data_inicio)}
                    </TableCell>
                    <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                      {a.nota_final != null ? formatarNota(a.nota_final) : '—'}
                    </TableCell>
                    <TableCell>
                      <StatusAuditoriaBadge status={a.status} />
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>

        <Divider />

        <TablePagination
          component="div"
          count={total}
          page={page}
          onPageChange={(_, novaPage) => setPage(novaPage)}
          rowsPerPage={TAMANHO_PAGINA_AUDITORIAS}
          rowsPerPageOptions={[TAMANHO_PAGINA_AUDITORIAS]}
          labelDisplayedRows={({ from, to, count }) =>
            `${from}–${to} de ${count !== -1 ? count : `mais de ${to}`}`
          }
        />
      </Paper>

      <NovaAuditoriaDialog
        aberto={dialogNova}
        onFechar={() => setDialogNova(false)}
        onCriada={(id) => navigate(`/auditorias/${id}`)}
      />
    </AppShell>
  )
}