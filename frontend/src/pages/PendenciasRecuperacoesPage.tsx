import AccountBalanceWalletOutlinedIcon from '@mui/icons-material/AccountBalanceWalletOutlined'
import EditOutlinedIcon from '@mui/icons-material/EditOutlined'
import PendingActionsOutlinedIcon from '@mui/icons-material/PendingActionsOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Checkbox from '@mui/material/Checkbox'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import FormControlLabel from '@mui/material/FormControlLabel'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TablePagination from '@mui/material/TablePagination'
import TableRow from '@mui/material/TableRow'
import Tabs from '@mui/material/Tabs'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { alpha } from '@mui/material/styles'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link as RouterLink, useSearchParams } from 'react-router-dom'
import { listarFiliaisAtivas } from '../api/cadastros'
import { ApiError } from '../api/client'
import { atualizarPendencia, listarPendencias, listarRecuperacoes } from '../api/gestaoSiai'
import { useAuth } from '../auth/useAuth'
import type { PendenciaOutput, PendenciaUpdateBody, SituacaoPendencia } from '../types/api'
import { formatarData, formatarInteiro, formatarMoedaBrl } from '../utils/formatacao'

const TAMANHO_PAGINA = 20

const SITUACOES_PENDENCIA: {
  valor: SituacaoPendencia
  rotulo: string
  cor: 'warning' | 'info' | 'success' | 'error'
}[] = [
  { valor: 'ABERTA', rotulo: 'Aberta', cor: 'warning' },
  { valor: 'EM_ANDAMENTO', rotulo: 'Em andamento', cor: 'info' },
  { valor: 'SOLUCIONADA', rotulo: 'Solucionada', cor: 'success' },
  { valor: 'REINCIDENTE', rotulo: 'Reincidente', cor: 'error' },
]

const META_SITUACAO: Record<
  SituacaoPendencia,
  {
    rotulo: string
    cor: 'warning' | 'info' | 'success' | 'error'
    corHex: string
    corTextoHex: string
  }
> = {
  ABERTA: { rotulo: 'Aberta', cor: 'warning', corHex: '#F59E0B', corTextoHex: '#FCD34D' },
  EM_ANDAMENTO: { rotulo: 'Em andamento', cor: 'info', corHex: '#38BDF8', corTextoHex: '#7DD3FC' },
  SOLUCIONADA: { rotulo: 'Solucionada', cor: 'success', corHex: '#10B981', corTextoHex: '#6EE7B7' },
  REINCIDENTE: { rotulo: 'Reincidente', cor: 'error', corHex: '#F87171', corTextoHex: '#FCA5A5' },
}

function extrairMensagemErro(err: unknown, fallback: string): string {
  if (err instanceof ApiError && err.message) {
    return err.message
  }
  return fallback
}

function AtualizarPendenciaDialog({
  pendencia,
  salvando,
  erro,
  onLimparErro,
  onFechar,
  onSalvar,
}: {
  pendencia: PendenciaOutput | null
  salvando: boolean
  erro: string | null
  onLimparErro: () => void
  onFechar: () => void
  onSalvar: (id: number, body: PendenciaUpdateBody) => void
}) {
  const [situacao, setSituacao] = useState<SituacaoPendencia>(pendencia?.situacao ?? 'ABERTA')
  const [evolucao, setEvolucao] = useState(pendencia?.evolucao ?? '')
  const [reincidente, setReincidente] = useState(pendencia?.reincidente ?? false)
  const [dataSolucao, setDataSolucao] = useState(pendencia?.data_solucao ?? '')

  function aoSalvar() {
    if (!pendencia) return
    onSalvar(pendencia.id, {
      situacao,
      evolucao: evolucao.trim() || null,
      reincidente,
      data_solucao: dataSolucao || null,
    })
  }

  return (
    <Dialog
      open={Boolean(pendencia)}
      onClose={() => {
        if (!salvando) onFechar()
      }}
      fullWidth
      maxWidth="sm"
      aria-labelledby="titulo-atualizar-pendencia"
    >
      <DialogTitle id="titulo-atualizar-pendencia" sx={{ fontWeight: 600 }}>
        Atualizar pendência
      </DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2} sx={{ mt: 0.5 }}>
          {erro && (
            <Alert severity="error" onClose={onLimparErro}>
              {erro}
            </Alert>
          )}
          {pendencia && (
            <Typography variant="body2" color="text.secondary">
              <strong>{pendencia.filial_nome}</strong> — Relatório{' '}
              {pendencia.auditoria_origem_codigo}
            </Typography>
          )}
          <TextField
            select
            label="Situação da pendência"
            size="small"
            value={situacao}
            onChange={(e) => setSituacao(e.target.value as SituacaoPendencia)}
            disabled={salvando}
            fullWidth
          >
            {SITUACOES_PENDENCIA.map((s) => (
              <MenuItem key={s.valor} value={s.valor}>
                {s.rotulo}
              </MenuItem>
            ))}
          </TextField>

          <TextField
            label="Evolução / providências"
            size="small"
            multiline
            minRows={3}
            value={evolucao}
            onChange={(e) => setEvolucao(e.target.value)}
            disabled={salvando}
            fullWidth
          />

          <TextField
            label="Data da solução"
            type="date"
            size="small"
            value={dataSolucao}
            onChange={(e) => setDataSolucao(e.target.value)}
            slotProps={{ inputLabel: { shrink: true } }}
            helperText="Preenchida automaticamente pelo servidor ao marcar como Solucionada, se deixada em branco."
            disabled={salvando}
            fullWidth
          />

          <FormControlLabel
            control={
              <Checkbox
                checked={reincidente}
                onChange={(e) => setReincidente(e.target.checked)}
                disabled={salvando}
              />
            }
            label="Marcar como reincidente"
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button disabled={salvando} onClick={onFechar} sx={{ fontWeight: 600 }}>
          Cancelar
        </Button>
        <Button variant="contained" disabled={salvando} onClick={aoSalvar} sx={{ fontWeight: 600 }}>
          {salvando ? 'Salvando…' : 'Salvar atualização'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export function PendenciasRecuperacoesPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const abaInicial = searchParams.get('aba') === 'recuperacoes' ? 1 : 0
  const [abaAtiva, setAbaAtiva] = useState<number>(abaInicial)

  // Filtros e paginação — Pendências
  const [filialPendId, setFilialPendId] = useState<number | ''>('')
  const [situacaoFiltro, setSituacaoFiltro] = useState<SituacaoPendencia | ''>('')
  const [pagePend, setPagePend] = useState(0)

  // Filtros e paginação — Recuperações
  const [filialRecId, setFilialRecId] = useState<number | ''>('')
  const [pageRec, setPageRec] = useState(0)

  // Diálogo de edição de pendência
  const [pendenciaEditando, setPendenciaEditando] = useState<PendenciaOutput | null>(null)
  const [erroDialog, setErroDialog] = useState<string | null>(null)
  const [sucessoBanner, setSucessoBanner] = useState<string | null>(null)

  const filiais = useQuery({
    queryKey: ['filiais', 'ativas'],
    queryFn: () => listarFiliaisAtivas(token!),
    enabled: !!token,
    staleTime: 5 * 60_000,
  })

  const pendencias = useQuery({
    queryKey: ['pendencias', pagePend, filialPendId, situacaoFiltro],
    queryFn: () =>
      listarPendencias(token!, {
        page: pagePend + 1,
        size: TAMANHO_PAGINA,
        filial_id: filialPendId === '' ? null : filialPendId,
        situacao: situacaoFiltro === '' ? null : situacaoFiltro,
      }),
    enabled: !!token && abaAtiva === 0,
  })

  const recuperacoes = useQuery({
    queryKey: ['recuperacoes', pageRec, filialRecId],
    queryFn: () =>
      listarRecuperacoes(token!, {
        page: pageRec + 1,
        size: TAMANHO_PAGINA,
        filial_id: filialRecId === '' ? null : filialRecId,
      }),
    enabled: !!token && abaAtiva === 1,
  })

  const mutacaoAtualizar = useMutation({
    mutationFn: ({ id, body }: { id: number; body: PendenciaUpdateBody }) =>
      atualizarPendencia(token!, id, body),
    onSuccess: async () => {
      setPendenciaEditando(null)
      setErroDialog(null)
      setSucessoBanner('Pendência atualizada com sucesso.')
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['pendencias'] }),
        queryClient.invalidateQueries({ queryKey: ['resumo'] }),
      ])
    },
    onError: (err) => {
      setErroDialog(extrairMensagemErro(err, 'Não foi possível atualizar a pendência.'))
    },
  })

  function abrirEdicao(p: PendenciaOutput) {
    setPendenciaEditando(p)
    setErroDialog(null)
  }

  function trocarAba(_ev: unknown, novaAba: number) {
    setAbaAtiva(novaAba)
    if (novaAba === 1) {
      setSearchParams({ aba: 'recuperacoes' }, { replace: true })
    } else {
      setSearchParams({}, { replace: true })
    }
  }

  const listaFiliais = filiais.data?.items ?? []
  const itensPend = pendencias.data?.items ?? []
  const totalPend = pendencias.data?.total ?? 0
  const temFiltroPend = filialPendId !== '' || situacaoFiltro !== ''

  const itensRec = recuperacoes.data?.items ?? []
  const totalRec = recuperacoes.data?.total ?? 0
  const totalRecuperadoBrl = itensRec.reduce((soma, item) => {
    const n = typeof item.valor === 'string' ? Number(item.valor) : item.valor
    return soma + (Number.isFinite(n) ? n : 0)
  }, 0)

  return (
    <>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" component="h1" sx={{ fontWeight: 700 }}>
          Pendências e Recuperações
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Acompanhamento de pendências entre visitas e valores financeiros recuperados por unidade.
        </Typography>
      </Box>

      {sucessoBanner && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSucessoBanner(null)}>
          {sucessoBanner}
        </Alert>
      )}

      <Paper
        variant="outlined"
        sx={{
          overflow: 'hidden',
          bgcolor: '#141923',
          borderRadius: '20px',
          border: '1px solid rgba(255, 255, 255, 0.08)',
        }}
      >
        <Tabs
          value={abaAtiva}
          onChange={trocarAba}
          aria-label="Abas de pendências e recuperação financeira"
          sx={{
            px: 2,
            bgcolor: '#0F131C',
            borderBottom: '1px solid rgba(255, 255, 255, 0.07)',
            '& .MuiTabs-indicator': { bgcolor: '#38BDF8' },
            '& .MuiTab-root.Mui-selected': { color: '#38BDF8' },
          }}
        >
          <Tab
            icon={<PendingActionsOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label="Pendências da Unidade"
            sx={{ fontWeight: 600 }}
          />
          <Tab
            icon={<AccountBalanceWalletOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label="Recuperação Financeira"
            sx={{ fontWeight: 600 }}
          />
        </Tabs>

        {abaAtiva === 0 && (
          <Box>
            <Box
              sx={{
                p: 2,
                display: 'flex',
                flexDirection: { xs: 'column', sm: 'row' },
                flexWrap: 'wrap',
                alignItems: { sm: 'center' },
                gap: 2,
              }}
            >
              <TextField
                select
                label="Filial"
                size="small"
                value={filialPendId}
                onChange={(e) => {
                  setFilialPendId(e.target.value === '' ? '' : Number(e.target.value))
                  setPagePend(0)
                }}
                sx={{ minWidth: 220 }}
              >
                <MenuItem value="">Todas</MenuItem>
                {listaFiliais.map((f) => (
                  <MenuItem key={f.id} value={f.id}>
                    {f.nome}
                  </MenuItem>
                ))}
              </TextField>

              <TextField
                select
                label="Situação"
                size="small"
                value={situacaoFiltro}
                onChange={(e) => {
                  setSituacaoFiltro(e.target.value as SituacaoPendencia | '')
                  setPagePend(0)
                }}
                sx={{ minWidth: 200 }}
              >
                <MenuItem value="">Todas</MenuItem>
                {SITUACOES_PENDENCIA.map((s) => (
                  <MenuItem key={s.valor} value={s.valor}>
                    {s.rotulo}
                  </MenuItem>
                ))}
              </TextField>

              {temFiltroPend && (
                <Button
                  size="small"
                  onClick={() => {
                    setFilialPendId('')
                    setSituacaoFiltro('')
                    setPagePend(0)
                  }}
                  sx={{ fontWeight: 600 }}
                >
                  Limpar filtros
                </Button>
              )}
            </Box>

            <Divider />

            {pendencias.error && (
              <Box sx={{ p: 2 }}>
                <Alert
                  severity="error"
                  action={
                    <Button color="inherit" size="small" onClick={() => void pendencias.refetch()}>
                      Tentar novamente
                    </Button>
                  }
                >
                  {extrairMensagemErro(pendencias.error, 'Não foi possível carregar as pendências.')}
                </Alert>
              </Box>
            )}

            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Filial</TableCell>
                    <TableCell>Relatório origem</TableCell>
                    <TableCell>Descrição e evolução</TableCell>
                    <TableCell>Situação</TableCell>
                    <TableCell>Solução</TableCell>
                    <TableCell align="right">Ações</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {pendencias.isLoading ? (
                    [0, 1, 2].map((idx) => (
                      <TableRow key={idx}>
                        <TableCell colSpan={6}>
                          <Skeleton height={36} />
                        </TableCell>
                      </TableRow>
                    ))
                  ) : itensPend.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={6}>
                        <Alert severity="info" sx={{ my: 1 }}>
                          {temFiltroPend
                            ? 'Nenhuma pendência encontrada com os filtros atuais.'
                            : 'Nenhuma pendência registrada até o momento.'}
                        </Alert>
                      </TableCell>
                    </TableRow>
                  ) : (
                    itensPend.map((p) => {
                      const meta = META_SITUACAO[p.situacao]
                      return (
                        <TableRow key={p.id} hover>
                          <TableCell sx={{ fontWeight: 600 }}>{p.filial_nome}</TableCell>
                          <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                            <RouterLink
                              to={`/auditorias/${p.auditoria_origem_id}`}
                              style={{ color: '#38BDF8', fontWeight: 600, textDecoration: 'none' }}
                            >
                              {p.auditoria_origem_codigo}
                            </RouterLink>
                          </TableCell>
                          <TableCell sx={{ maxWidth: 420 }}>
                            <Typography variant="body2" sx={{ fontWeight: 600 }}>
                              {p.descricao}
                            </Typography>
                            {p.evolucao && (
                              <Typography
                                variant="caption"
                                color="text.secondary"
                                sx={{ display: 'block', mt: 0.5, whiteSpace: 'pre-wrap' }}
                              >
                                Evolução: {p.evolucao}
                              </Typography>
                            )}
                          </TableCell>
                          <TableCell>
                            <Stack direction="row" spacing={0.5} useFlexGap sx={{ flexWrap: 'wrap' }}>
                              <Chip
                                label={meta.rotulo}
                                size="small"
                                sx={{
                                  fontWeight: 600,
                                  bgcolor: alpha(meta.corHex, 0.16),
                                  color: meta.corTextoHex,
                                  border: `1px solid ${alpha(meta.corHex, 0.28)}`,
                                }}
                              />
                              {p.reincidente && p.situacao !== 'REINCIDENTE' && (
                                <Chip
                                  label="Reincidente"
                                  size="small"
                                  sx={{
                                    fontWeight: 600,
                                    bgcolor: 'rgba(248, 113, 113, 0.16)',
                                    color: '#FCA5A5',
                                    border: '1px solid rgba(248, 113, 113, 0.28)',
                                  }}
                                />
                              )}
                            </Stack>
                          </TableCell>
                          <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                            {p.data_solucao ? formatarData(p.data_solucao) : '—'}
                            {p.auditoria_solucao_codigo && (
                              <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                                Rel. {p.auditoria_solucao_codigo}
                              </Typography>
                            )}
                          </TableCell>
                          <TableCell align="right">
                            <Button
                              size="small"
                              variant="outlined"
                              startIcon={<EditOutlinedIcon />}
                              onClick={() => abrirEdicao(p)}
                              sx={{ fontWeight: 600 }}
                            >
                              Atualizar
                            </Button>
                          </TableCell>
                        </TableRow>
                      )
                    })
                  )}
                </TableBody>
              </Table>
            </TableContainer>

            <Divider />

            <TablePagination
              component="div"
              count={totalPend}
              page={pagePend}
              onPageChange={(_, novaPage) => setPagePend(novaPage)}
              rowsPerPage={TAMANHO_PAGINA}
              rowsPerPageOptions={[TAMANHO_PAGINA]}
              labelDisplayedRows={({ from, to, count }) =>
                `${from}–${to} de ${count !== -1 ? count : `mais de ${to}`}`
              }
            />
          </Box>
        )}

        {abaAtiva === 1 && (
          <Box>
            <Box
              sx={{
                p: 2,
                display: 'flex',
                flexDirection: { xs: 'column', sm: 'row' },
                flexWrap: 'wrap',
                alignItems: { sm: 'center' },
                justifyContent: 'space-between',
                gap: 2,
              }}
            >
              <Box sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 2 }}>
                <TextField
                  select
                  label="Filial"
                  size="small"
                  value={filialRecId}
                  onChange={(e) => {
                    setFilialRecId(e.target.value === '' ? '' : Number(e.target.value))
                    setPageRec(0)
                  }}
                  sx={{ minWidth: 220 }}
                >
                  <MenuItem value="">Todas</MenuItem>
                  {listaFiliais.map((f) => (
                    <MenuItem key={f.id} value={f.id}>
                      {f.nome}
                    </MenuItem>
                  ))}
                </TextField>
                {filialRecId !== '' && (
                  <Button
                    size="small"
                    onClick={() => {
                      setFilialRecId('')
                      setPageRec(0)
                    }}
                    sx={{ fontWeight: 600 }}
                  >
                    Limpar filtro
                  </Button>
                )}
              </Box>

              <Card
                variant="outlined"
                sx={{
                  minWidth: 240,
                  bgcolor: '#0F131C',
                  borderRadius: '14px',
                  border: '1px solid rgba(245, 158, 11, 0.24)',
                  backgroundImage:
                    'radial-gradient(circle at 90% 50%, rgba(245, 158, 11, 0.14), transparent 70%)',
                }}
              >
                <CardContent sx={{ py: 1.5, '&:last-child': { pb: 1.5 } }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                    Total recuperado ({formatarInteiro(totalRec)} registros)
                  </Typography>
                  <Typography
                    variant="h6"
                    sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: '#6EE7B7' }}
                  >
                    {formatarMoedaBrl(totalRecuperadoBrl)}
                  </Typography>
                </CardContent>
              </Card>
            </Box>

            <Divider />

            {recuperacoes.error && (
              <Box sx={{ p: 2 }}>
                <Alert
                  severity="error"
                  action={
                    <Button color="inherit" size="small" onClick={() => void recuperacoes.refetch()}>
                      Tentar novamente
                    </Button>
                  }
                >
                  {extrairMensagemErro(
                    recuperacoes.error,
                    'Não foi possível carregar as recuperações financeiras.',
                  )}
                </Alert>
              </Box>
            )}

            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell align="right">Valor</TableCell>
                    <TableCell>Data</TableCell>
                    <TableCell>Filial</TableCell>
                    <TableCell>Relatório</TableCell>
                    <TableCell>Descrição</TableCell>
                    <TableCell>Registrado por</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {recuperacoes.isLoading ? (
                    [0, 1, 2].map((idx) => (
                      <TableRow key={idx}>
                        <TableCell colSpan={6}>
                          <Skeleton height={36} />
                        </TableCell>
                      </TableRow>
                    ))
                  ) : itensRec.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={6}>
                        <Alert severity="info" sx={{ my: 1 }}>
                          {filialRecId !== ''
                            ? 'Nenhuma recuperação financeira encontrada para a filial selecionada.'
                            : 'Nenhuma recuperação financeira registrada até o momento.'}
                        </Alert>
                      </TableCell>
                    </TableRow>
                  ) : (
                    itensRec.map((r) => (
                      <TableRow key={r.id} hover>
                        <TableCell
                          align="right"
                          sx={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums', color: '#6EE7B7' }}
                        >
                          {formatarMoedaBrl(r.valor)}
                        </TableCell>
                        <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                          {formatarData(r.data_recuperacao)}
                        </TableCell>
                        <TableCell sx={{ fontWeight: 600 }}>{r.filial_nome}</TableCell>
                        <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                          <RouterLink
                            to={`/auditorias/${r.auditoria_id}`}
                            style={{ color: '#38BDF8', fontWeight: 600, textDecoration: 'none' }}
                          >
                            {r.auditoria_codigo}
                          </RouterLink>
                        </TableCell>
                        <TableCell sx={{ maxWidth: 380 }}>{r.descricao}</TableCell>
                        <TableCell>{r.registrado_por_nome}</TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </TableContainer>

            <Divider />

            <TablePagination
              component="div"
              count={totalRec}
              page={pageRec}
              onPageChange={(_, novaPage) => setPageRec(novaPage)}
              rowsPerPage={TAMANHO_PAGINA}
              rowsPerPageOptions={[TAMANHO_PAGINA]}
              labelDisplayedRows={({ from, to, count }) =>
                `${from}–${to} de ${count !== -1 ? count : `mais de ${to}`}`
              }
            />
          </Box>
        )}
      </Paper>

      <AtualizarPendenciaDialog
        key={pendenciaEditando?.id ?? 'fechado'}
        pendencia={pendenciaEditando}
        salvando={mutacaoAtualizar.isPending}
        erro={erroDialog}
        onLimparErro={() => setErroDialog(null)}
        onFechar={() => setPendenciaEditando(null)}
        onSalvar={(id, body) => mutacaoAtualizar.mutate({ id, body })}
      />
    </>
  )
}
