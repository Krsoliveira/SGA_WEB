import AddOutlinedIcon from '@mui/icons-material/AddOutlined'
import CalendarMonthOutlinedIcon from '@mui/icons-material/CalendarMonthOutlined'
import DeleteOutlinedIcon from '@mui/icons-material/DeleteOutlined'
import EditOutlinedIcon from '@mui/icons-material/EditOutlined'
import TableChartOutlinedIcon from '@mui/icons-material/TableChartOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import LinearProgress from '@mui/material/LinearProgress'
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
import {
  atualizarVisitaCronograma,
  criarVisitaCronograma,
  listarCronograma,
  obterMatrizPlanejamentoAnual,
  removerVisitaCronograma,
  salvarMetaPlanejamentoAnual,
} from '../api/planejamento'
import { listarUsuarios } from '../api/usuarios'
import { useAuth } from '../auth/useAuth'
import type {
  CronogramaVisitaCreateBody,
  CronogramaVisitaOutput,
  CronogramaVisitaUpdateBody,
  FilialOutput,
  LinhaPlanejamentoAnualOutput,
  PlanejamentoAnualMetaBody,
  SituacaoCronograma,
  UsuarioOutput,
} from '../types/api'
import { formatarData, formatarInteiro, formatarPercentual } from '../utils/formatacao'

const TAMANHO_PAGINA = 20
const ANO_PADRAO = 2026
const ANOS_DISPONIVEIS = [2025, 2026, 2027]

const TRIMESTRES = [
  { valor: 1, rotulo: '1º Trimestre (T1)' },
  { valor: 2, rotulo: '2º Trimestre (T2)' },
  { valor: 3, rotulo: '3º Trimestre (T3)' },
  { valor: 4, rotulo: '4º Trimestre (T4)' },
]

const SITUACOES_CRONOGRAMA: {
  valor: SituacaoCronograma
  rotulo: string
  cor: 'info' | 'warning' | 'success' | 'error' | 'default'
}[] = [
  { valor: 'PLANEJADA', rotulo: 'Planejada', cor: 'info' },
  { valor: 'EM_EXECUCAO', rotulo: 'Em execução', cor: 'warning' },
  { valor: 'REALIZADA', rotulo: 'Realizada', cor: 'success' },
  { valor: 'ADIADA', rotulo: 'Adiada', cor: 'warning' },
  { valor: 'CANCELADA', rotulo: 'Cancelada', cor: 'error' },
]

const META_SITUACAO_CRONOGRAMA: Record<
  SituacaoCronograma,
  {
    rotulo: string
    cor: 'info' | 'warning' | 'success' | 'error' | 'default'
    corHex: string
    corTextoHex: string
  }
> = {
  PLANEJADA: { rotulo: 'Planejada', cor: 'info', corHex: '#38BDF8', corTextoHex: '#7DD3FC' },
  EM_EXECUCAO: { rotulo: 'Em execução', cor: 'warning', corHex: '#F59E0B', corTextoHex: '#FCD34D' },
  REALIZADA: { rotulo: 'Realizada', cor: 'success', corHex: '#10B981', corTextoHex: '#6EE7B7' },
  ADIADA: { rotulo: 'Adiada', cor: 'warning', corHex: '#F59E0B', corTextoHex: '#FCD34D' },
  CANCELADA: { rotulo: 'Cancelada', cor: 'error', corHex: '#F87171', corTextoHex: '#FCA5A5' },
}

function corExecucaoPercentual(percentual: number): string {
  if (percentual >= 80) return '#10B981'
  if (percentual >= 50) return '#F59E0B'
  return percentual > 0 ? '#38BDF8' : '#64748B'
}

function extrairMensagemErro(err: unknown, fallback: string): string {
  if (err instanceof ApiError && err.message) {
    return err.message
  }
  return fallback
}

function parseInteiroNaoNegativo(valor: string): number | null {
  if (valor.trim() === '') return null
  const numero = Number(valor)
  if (!Number.isInteger(numero) || numero < 0) return null
  return numero
}

function formatarPeriodo(inicio: string | null, fim: string | null): string {
  if (!inicio && !fim) return '—'
  if (inicio && fim) return `${formatarData(inicio)} a ${formatarData(fim)}`
  return formatarData((inicio ?? fim)!)
}

function EditarMetasDialog({
  ano,
  linha,
  salvando,
  erro,
  onLimparErro,
  onFechar,
  onSalvar,
}: {
  ano: number
  linha: LinhaPlanejamentoAnualOutput | null
  salvando: boolean
  erro: string | null
  onLimparErro: () => void
  onFechar: () => void
  onSalvar: (filialId: number, body: PlanejamentoAnualMetaBody) => void
}) {
  const [t1, setT1] = useState(String(linha?.t1_planejado ?? 0))
  const [t2, setT2] = useState(String(linha?.t2_planejado ?? 0))
  const [t3, setT3] = useState(String(linha?.t3_planejado ?? 0))
  const [t4, setT4] = useState(String(linha?.t4_planejado ?? 0))
  const [observacao, setObservacao] = useState(linha?.observacao ?? '')
  const [erroValidacao, setErroValidacao] = useState<string | null>(null)

  function aoSalvar() {
    if (!linha) return
    const v1 = parseInteiroNaoNegativo(t1)
    const v2 = parseInteiroNaoNegativo(t2)
    const v3 = parseInteiroNaoNegativo(t3)
    const v4 = parseInteiroNaoNegativo(t4)
    if (v1 === null || v2 === null || v3 === null || v4 === null) {
      setErroValidacao('Informe valores inteiros maiores ou iguais a zero para T1, T2, T3 e T4.')
      return
    }
    setErroValidacao(null)
    onSalvar(linha.filial_id, {
      t1_planejado: v1,
      t2_planejado: v2,
      t3_planejado: v3,
      t4_planejado: v4,
      observacao: observacao.trim() || null,
    })
  }

  return (
    <Dialog
      open={Boolean(linha)}
      onClose={() => {
        if (!salvando) onFechar()
      }}
      fullWidth
      maxWidth="sm"
      aria-labelledby="titulo-editar-metas"
    >
      <DialogTitle id="titulo-editar-metas" sx={{ fontWeight: 600 }}>
        Editar metas — {ano}
      </DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2} sx={{ mt: 0.5 }}>
          {(erroValidacao || erro) && (
            <Alert
              severity="error"
              onClose={() => {
                setErroValidacao(null)
                onLimparErro()
              }}
            >
              {erroValidacao ?? erro}
            </Alert>
          )}
          {linha && (
            <Typography variant="body2" color="text.secondary">
              Unidade: <strong>{linha.filial_nome}</strong>
            </Typography>
          )}

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr 1fr', sm: 'repeat(4, 1fr)' },
              gap: 2,
            }}
          >
            <TextField
              label="T1 planejado"
              type="number"
              size="small"
              value={t1}
              onChange={(e) => setT1(e.target.value)}
              slotProps={{ htmlInput: { min: 0, step: 1 } }}
              disabled={salvando}
              fullWidth
            />
            <TextField
              label="T2 planejado"
              type="number"
              size="small"
              value={t2}
              onChange={(e) => setT2(e.target.value)}
              slotProps={{ htmlInput: { min: 0, step: 1 } }}
              disabled={salvando}
              fullWidth
            />
            <TextField
              label="T3 planejado"
              type="number"
              size="small"
              value={t3}
              onChange={(e) => setT3(e.target.value)}
              slotProps={{ htmlInput: { min: 0, step: 1 } }}
              disabled={salvando}
              fullWidth
            />
            <TextField
              label="T4 planejado"
              type="number"
              size="small"
              value={t4}
              onChange={(e) => setT4(e.target.value)}
              slotProps={{ htmlInput: { min: 0, step: 1 } }}
              disabled={salvando}
              fullWidth
            />
          </Box>

          <TextField
            label="Observação"
            size="small"
            multiline
            minRows={3}
            value={observacao}
            onChange={(e) => setObservacao(e.target.value)}
            disabled={salvando}
            fullWidth
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button disabled={salvando} onClick={onFechar} sx={{ fontWeight: 600 }}>
          Cancelar
        </Button>
        <Button variant="contained" disabled={salvando} onClick={aoSalvar} sx={{ fontWeight: 600 }}>
          {salvando ? 'Salvando…' : 'Salvar metas'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}

function AgendarVisitaDialog({
  aberto,
  filiais,
  usuarios,
  salvando,
  erro,
  onLimparErro,
  onFechar,
  onSalvar,
}: {
  aberto: boolean
  filiais: FilialOutput[]
  usuarios: UsuarioOutput[]
  salvando: boolean
  erro: string | null
  onLimparErro: () => void
  onFechar: () => void
  onSalvar: (body: CronogramaVisitaCreateBody) => void
}) {
  const [filialId, setFilialId] = useState<number | ''>('')
  const [dataInicio, setDataInicio] = useState('')
  const [dataFim, setDataFim] = useState('')
  const [auditorLiderId, setAuditorLiderId] = useState<number | ''>('')
  const [observacao, setObservacao] = useState('')
  const [erroValidacao, setErroValidacao] = useState<string | null>(null)

  function aoSalvar() {
    if (filialId === '') {
      setErroValidacao('Selecione a filial da visita.')
      return
    }
    if (!dataInicio || !dataFim) {
      setErroValidacao('Informe as datas previstas de início e fim.')
      return
    }
    if (dataFim < dataInicio) {
      setErroValidacao('A data prevista de fim deve ser igual ou posterior à data de início.')
      return
    }
    setErroValidacao(null)
    onSalvar({
      filial_id: filialId,
      data_inicio_prevista: dataInicio,
      data_fim_prevista: dataFim,
      auditor_lider_id: auditorLiderId === '' ? null : auditorLiderId,
      observacao: observacao.trim() || null,
    })
  }

  return (
    <Dialog
      open={aberto}
      onClose={() => {
        if (!salvando) onFechar()
      }}
      fullWidth
      maxWidth="sm"
      aria-labelledby="titulo-agendar-visita"
    >
      <DialogTitle id="titulo-agendar-visita" sx={{ fontWeight: 600 }}>
        Agendar visita
      </DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2} sx={{ mt: 0.5 }}>
          {(erroValidacao || erro) && (
            <Alert
              severity="error"
              onClose={() => {
                setErroValidacao(null)
                onLimparErro()
              }}
            >
              {erroValidacao ?? erro}
            </Alert>
          )}

          <TextField
            select
            required
            label="Filial"
            size="small"
            value={filialId}
            onChange={(e) => setFilialId(e.target.value === '' ? '' : Number(e.target.value))}
            disabled={salvando}
            fullWidth
          >
            <MenuItem value="">Selecione uma filial</MenuItem>
            {filiais.map((f) => (
              <MenuItem key={f.id} value={f.id}>
                {f.nome}
              </MenuItem>
            ))}
          </TextField>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
              gap: 2,
            }}
          >
            <TextField
              required
              label="Data prevista início"
              type="date"
              size="small"
              value={dataInicio}
              onChange={(e) => setDataInicio(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              disabled={salvando}
              fullWidth
            />
            <TextField
              required
              label="Data prevista fim"
              type="date"
              size="small"
              value={dataFim}
              onChange={(e) => setDataFim(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              disabled={salvando}
              fullWidth
            />
          </Box>

          <TextField
            select
            label="Auditor líder (opcional)"
            size="small"
            value={auditorLiderId}
            onChange={(e) => setAuditorLiderId(e.target.value === '' ? '' : Number(e.target.value))}
            disabled={salvando}
            fullWidth
          >
            <MenuItem value="">Não definido</MenuItem>
            {usuarios.map((u) => (
              <MenuItem key={u.id} value={u.id}>
                {u.nome_completo}
              </MenuItem>
            ))}
          </TextField>

          <TextField
            label="Observação"
            size="small"
            multiline
            minRows={3}
            value={observacao}
            onChange={(e) => setObservacao(e.target.value)}
            disabled={salvando}
            fullWidth
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button disabled={salvando} onClick={onFechar} sx={{ fontWeight: 600 }}>
          Cancelar
        </Button>
        <Button variant="contained" disabled={salvando} onClick={aoSalvar} sx={{ fontWeight: 600 }}>
          {salvando ? 'Salvando…' : 'Agendar visita'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}

function AtualizarVisitaDialog({
  visita,
  usuarios,
  salvando,
  erro,
  onLimparErro,
  onFechar,
  onSalvar,
}: {
  visita: CronogramaVisitaOutput | null
  usuarios: UsuarioOutput[]
  salvando: boolean
  erro: string | null
  onLimparErro: () => void
  onFechar: () => void
  onSalvar: (visitaId: number, body: CronogramaVisitaUpdateBody) => void
}) {
  const [situacao, setSituacao] = useState<SituacaoCronograma>(visita?.situacao ?? 'PLANEJADA')
  const [dataPrevInicio, setDataPrevInicio] = useState(visita?.data_inicio_prevista ?? '')
  const [dataPrevFim, setDataPrevFim] = useState(visita?.data_fim_prevista ?? '')
  const [dataRealInicio, setDataRealInicio] = useState(visita?.data_inicio_realizada ?? '')
  const [dataRealFim, setDataRealFim] = useState(visita?.data_fim_realizada ?? '')
  const [auditorLiderId, setAuditorLiderId] = useState<number | ''>(visita?.auditor_lider_id ?? '')
  const [observacao, setObservacao] = useState(visita?.observacao ?? '')
  const [erroValidacao, setErroValidacao] = useState<string | null>(null)

  function aoSalvar() {
    if (!visita) return
    if (dataPrevInicio && dataPrevFim && dataPrevFim < dataPrevInicio) {
      setErroValidacao('A data prevista de fim deve ser igual ou posterior à data prevista de início.')
      return
    }
    if (dataRealInicio && dataRealFim && dataRealFim < dataRealInicio) {
      setErroValidacao('A data realizada de fim deve ser igual ou posterior à data realizada de início.')
      return
    }
    setErroValidacao(null)
    onSalvar(visita.id, {
      situacao,
      data_inicio_prevista: dataPrevInicio || null,
      data_fim_prevista: dataPrevFim || null,
      data_inicio_realizada: dataRealInicio || null,
      data_fim_realizada: dataRealFim || null,
      auditor_lider_id: auditorLiderId === '' ? null : auditorLiderId,
      observacao: observacao.trim() || null,
    })
  }

  return (
    <Dialog
      open={Boolean(visita)}
      onClose={() => {
        if (!salvando) onFechar()
      }}
      fullWidth
      maxWidth="sm"
      aria-labelledby="titulo-atualizar-visita"
    >
      <DialogTitle id="titulo-atualizar-visita" sx={{ fontWeight: 600 }}>
        Atualizar visita
      </DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2} sx={{ mt: 0.5 }}>
          {(erroValidacao || erro) && (
            <Alert
              severity="error"
              onClose={() => {
                setErroValidacao(null)
                onLimparErro()
              }}
            >
              {erroValidacao ?? erro}
            </Alert>
          )}
          {visita && (
            <Typography variant="body2" color="text.secondary">
              Unidade: <strong>{visita.filial_nome}</strong> (T{visita.trimestre}/{visita.ano})
            </Typography>
          )}

          <TextField
            select
            label="Situação"
            size="small"
            value={situacao}
            onChange={(e) => setSituacao(e.target.value as SituacaoCronograma)}
            disabled={salvando}
            fullWidth
          >
            {SITUACOES_CRONOGRAMA.map((s) => (
              <MenuItem key={s.valor} value={s.valor}>
                {s.rotulo}
              </MenuItem>
            ))}
          </TextField>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
              gap: 2,
            }}
          >
            <TextField
              label="Data prevista início"
              type="date"
              size="small"
              value={dataPrevInicio}
              onChange={(e) => setDataPrevInicio(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              disabled={salvando}
              fullWidth
            />
            <TextField
              label="Data prevista fim"
              type="date"
              size="small"
              value={dataPrevFim}
              onChange={(e) => setDataPrevFim(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              disabled={salvando}
              fullWidth
            />
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
              gap: 2,
            }}
          >
            <TextField
              label="Data realizada início"
              type="date"
              size="small"
              value={dataRealInicio}
              onChange={(e) => setDataRealInicio(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              disabled={salvando}
              fullWidth
            />
            <TextField
              label="Data realizada fim"
              type="date"
              size="small"
              value={dataRealFim}
              onChange={(e) => setDataRealFim(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              disabled={salvando}
              fullWidth
            />
          </Box>

          <TextField
            select
            label="Auditor líder (opcional)"
            size="small"
            value={auditorLiderId}
            onChange={(e) => setAuditorLiderId(e.target.value === '' ? '' : Number(e.target.value))}
            disabled={salvando}
            fullWidth
          >
            <MenuItem value="">Não definido</MenuItem>
            {usuarios.map((u) => (
              <MenuItem key={u.id} value={u.id}>
                {u.nome_completo}
              </MenuItem>
            ))}
          </TextField>

          <TextField
            label="Observação"
            size="small"
            multiline
            minRows={3}
            value={observacao}
            onChange={(e) => setObservacao(e.target.value)}
            disabled={salvando}
            fullWidth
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

function RemoverVisitaDialog({
  visita,
  removendo,
  erro,
  onLimparErro,
  onFechar,
  onConfirmar,
}: {
  visita: CronogramaVisitaOutput | null
  removendo: boolean
  erro: string | null
  onLimparErro: () => void
  onFechar: () => void
  onConfirmar: (visitaId: number) => void
}) {
  return (
    <Dialog
      open={Boolean(visita)}
      onClose={() => {
        if (!removendo) onFechar()
      }}
      fullWidth
      maxWidth="xs"
      aria-labelledby="titulo-remover-visita"
    >
      <DialogTitle id="titulo-remover-visita" sx={{ fontWeight: 600 }}>
        Remover visita do cronograma
      </DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          {erro && (
            <Alert severity="error" onClose={onLimparErro}>
              {erro}
            </Alert>
          )}
          {visita && (
            <Typography variant="body2">
              Confirma a remoção da visita prevista para <strong>{visita.filial_nome}</strong> no
              período{' '}
              <strong>
                {formatarPeriodo(visita.data_inicio_prevista, visita.data_fim_prevista)}
              </strong>
              ? Esta ação não pode ser desfeita.
            </Typography>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button disabled={removendo} onClick={onFechar} sx={{ fontWeight: 600 }}>
          Cancelar
        </Button>
        <Button
          variant="contained"
          color="error"
          disabled={removendo || !visita}
          onClick={() => visita && onConfirmar(visita.id)}
          sx={{ fontWeight: 600 }}
        >
          {removendo ? 'Removendo…' : 'Remover visita'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export function PlanejamentoCronogramaPage() {
  const { token, usuario } = useAuth()
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const abaInicial = searchParams.get('aba') === 'cronograma' ? 1 : 0
  const [abaAtiva, setAbaAtiva] = useState<number>(abaInicial)
  const [ano, setAno] = useState<number>(ANO_PADRAO)

  // Filtros e paginação — Cronograma
  const [trimestreFiltro, setTrimestreFiltro] = useState<number | ''>('')
  const [filialFiltro, setFilialFiltro] = useState<number | ''>('')
  const [situacaoFiltro, setSituacaoFiltro] = useState<SituacaoCronograma | ''>('')
  const [pageCronograma, setPageCronograma] = useState(0)

  // Diálogos e banners
  const [linhaEditando, setLinhaEditando] = useState<LinhaPlanejamentoAnualOutput | null>(null)
  const [dialogAgendarAberto, setDialogAgendarAberto] = useState(false)
  const [visitaEditando, setVisitaEditando] = useState<CronogramaVisitaOutput | null>(null)
  const [visitaRemovendo, setVisitaRemovendo] = useState<CronogramaVisitaOutput | null>(null)
  const [erroDialog, setErroDialog] = useState<string | null>(null)
  const [sucessoBanner, setSucessoBanner] = useState<string | null>(null)

  const podeGerenciar = usuario?.role === 'ADMIN' || usuario?.role === 'MANAGER'

  const matriz = useQuery({
    queryKey: ['planejamento-anual', ano],
    queryFn: () => obterMatrizPlanejamentoAnual(token!, ano),
    enabled: !!token && abaAtiva === 0,
  })

  const filiais = useQuery({
    queryKey: ['filiais', 'ativas'],
    queryFn: () => listarFiliaisAtivas(token!),
    enabled: !!token && abaAtiva === 1,
    staleTime: 5 * 60_000,
  })

  const usuarios = useQuery({
    queryKey: ['usuarios', 'ativos-cronograma'],
    queryFn: () => listarUsuarios(token!, { ativo: true, size: 100 }),
    enabled: !!token && podeGerenciar && abaAtiva === 1,
    staleTime: 5 * 60_000,
  })

  const cronograma = useQuery({
    queryKey: ['cronograma', ano, pageCronograma, trimestreFiltro, filialFiltro, situacaoFiltro],
    queryFn: () =>
      listarCronograma(token!, {
        page: pageCronograma + 1,
        size: TAMANHO_PAGINA,
        ano,
        trimestre: trimestreFiltro === '' ? null : trimestreFiltro,
        filial_id: filialFiltro === '' ? null : filialFiltro,
        situacao: situacaoFiltro === '' ? null : situacaoFiltro,
      }),
    enabled: !!token && abaAtiva === 1,
  })

  const mutacaoSalvarMeta = useMutation({
    mutationFn: ({ filialId, body }: { filialId: number; body: PlanejamentoAnualMetaBody }) =>
      salvarMetaPlanejamentoAnual(token!, ano, filialId, body),
    onSuccess: async () => {
      setLinhaEditando(null)
      setErroDialog(null)
      setSucessoBanner('Metas do planejamento anual atualizadas com sucesso.')
      await queryClient.invalidateQueries({ queryKey: ['planejamento-anual'] })
    },
    onError: (err) => {
      setErroDialog(extrairMensagemErro(err, 'Não foi possível salvar as metas do planejamento.'))
    },
  })

  const mutacaoCriarVisita = useMutation({
    mutationFn: (body: CronogramaVisitaCreateBody) => criarVisitaCronograma(token!, body),
    onSuccess: async () => {
      setDialogAgendarAberto(false)
      setErroDialog(null)
      setSucessoBanner('Visita agendada no cronograma com sucesso.')
      await queryClient.invalidateQueries({ queryKey: ['cronograma'] })
    },
    onError: (err) => {
      setErroDialog(extrairMensagemErro(err, 'Não foi possível agendar a visita.'))
    },
  })

  const mutacaoAtualizarVisita = useMutation({
    mutationFn: ({ visitaId, body }: { visitaId: number; body: CronogramaVisitaUpdateBody }) =>
      atualizarVisitaCronograma(token!, visitaId, body),
    onSuccess: async () => {
      setVisitaEditando(null)
      setErroDialog(null)
      setSucessoBanner('Visita do cronograma atualizada com sucesso.')
      await queryClient.invalidateQueries({ queryKey: ['cronograma'] })
    },
    onError: (err) => {
      setErroDialog(extrairMensagemErro(err, 'Não foi possível atualizar a visita.'))
    },
  })

  const mutacaoRemoverVisita = useMutation({
    mutationFn: (visitaId: number) => removerVisitaCronograma(token!, visitaId),
    onSuccess: async () => {
      setVisitaRemovendo(null)
      setErroDialog(null)
      setSucessoBanner('Visita removida do cronograma com sucesso.')
      await queryClient.invalidateQueries({ queryKey: ['cronograma'] })
    },
    onError: (err) => {
      setErroDialog(extrairMensagemErro(err, 'Não foi possível remover a visita.'))
    },
  })

  function trocarAba(_ev: unknown, novaAba: number) {
    setAbaAtiva(novaAba)
    if (novaAba === 1) {
      setSearchParams({ aba: 'cronograma' }, { replace: true })
    } else {
      setSearchParams({}, { replace: true })
    }
  }

  const linhasMatriz = matriz.data?.itens ?? []
  const listaFiliais = filiais.data?.items ?? []
  const listaUsuarios = usuarios.data?.items ?? []
  const itensCronograma = cronograma.data?.items ?? []
  const totalCronograma = cronograma.data?.total ?? 0
  const temFiltroCronograma =
    trimestreFiltro !== '' || filialFiltro !== '' || situacaoFiltro !== ''
  const colSpanMatriz = podeGerenciar ? 8 : 7
  const colSpanCronograma = podeGerenciar ? 8 : 7

  return (
    <>
      <Box
        sx={{
          mb: 3,
          display: 'flex',
          flexDirection: { xs: 'column', sm: 'row' },
          justifyContent: 'space-between',
          alignItems: { sm: 'center' },
          gap: 2,
        }}
      >
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 700 }}>
            Planejamento e Cronograma
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Metas trimestrais por unidade (Planejado × Realizado) e programação de visitas de
            auditoria.
          </Typography>
        </Box>

        <TextField
          select
          label="Ano de exercício"
          size="small"
          value={ano}
          onChange={(e) => {
            setAno(Number(e.target.value))
            setPageCronograma(0)
          }}
          sx={{ minWidth: 160 }}
        >
          {ANOS_DISPONIVEIS.map((opcaoAno) => (
            <MenuItem key={opcaoAno} value={opcaoAno}>
              {opcaoAno}
            </MenuItem>
          ))}
        </TextField>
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
          aria-label="Abas de planejamento anual e cronograma de visitas"
          sx={{
            px: 2,
            bgcolor: '#0F131C',
            borderBottom: '1px solid rgba(255, 255, 255, 0.07)',
            '& .MuiTabs-indicator': { bgcolor: '#38BDF8' },
            '& .MuiTab-root.Mui-selected': { color: '#38BDF8' },
          }}
        >
          <Tab
            icon={<TableChartOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label="Matriz Trimestral"
            sx={{ fontWeight: 600 }}
          />
          <Tab
            icon={<CalendarMonthOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label="Cronograma de Visitas"
            sx={{ fontWeight: 600 }}
          />
        </Tabs>

        {abaAtiva === 0 && (
          <Box>
            <Box
              sx={{
                p: 2,
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' },
                gap: 2,
              }}
            >
              <Card
                variant="outlined"
                sx={{
                  bgcolor: '#0F131C',
                  borderRadius: '14px',
                  border: '1px solid rgba(255, 255, 255, 0.06)',
                }}
              >
                <CardContent sx={{ py: 1.75, '&:last-child': { pb: 1.75 } }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                    Total Planejado
                  </Typography>
                  {matriz.isLoading ? (
                    <Skeleton width={80} height={32} />
                  ) : (
                    <Typography
                      variant="h5"
                      sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: '#F8FAFC' }}
                    >
                      {formatarInteiro(matriz.data?.total_planejado ?? 0)}
                    </Typography>
                  )}
                </CardContent>
              </Card>

              <Card
                variant="outlined"
                sx={{
                  bgcolor: '#0F131C',
                  borderRadius: '14px',
                  border: '1px solid rgba(16, 185, 129, 0.22)',
                }}
              >
                <CardContent sx={{ py: 1.75, '&:last-child': { pb: 1.75 } }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                    Total Realizado
                  </Typography>
                  {matriz.isLoading ? (
                    <Skeleton width={80} height={32} />
                  ) : (
                    <Typography
                      variant="h5"
                      sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: '#6EE7B7' }}
                    >
                      {formatarInteiro(matriz.data?.total_realizado ?? 0)}
                    </Typography>
                  )}
                </CardContent>
              </Card>

              <Card
                variant="outlined"
                sx={{
                  bgcolor: '#0F131C',
                  borderRadius: '14px',
                  border: '1px solid rgba(56, 189, 248, 0.22)',
                }}
              >
                <CardContent sx={{ py: 1.75, '&:last-child': { pb: 1.75 } }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                    % Execução
                  </Typography>
                  {matriz.isLoading ? (
                    <Skeleton width={96} height={32} />
                  ) : (
                    <Typography
                      variant="h5"
                      sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: '#7DD3FC' }}
                    >
                      {formatarPercentual(matriz.data?.percentual_execucao ?? 0)}
                    </Typography>
                  )}
                </CardContent>
              </Card>
            </Box>

            <Divider />

            {matriz.error && (
              <Box sx={{ p: 2 }}>
                <Alert
                  severity="error"
                  action={
                    <Button color="inherit" size="small" onClick={() => void matriz.refetch()}>
                      Tentar novamente
                    </Button>
                  }
                >
                  {extrairMensagemErro(
                    matriz.error,
                    'Não foi possível carregar a matriz de planejamento anual.',
                  )}
                </Alert>
              </Box>
            )}

            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell sx={{ fontWeight: 600 }}>Filial</TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      T1
                    </TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      T2
                    </TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      T3
                    </TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      T4
                    </TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      Total
                    </TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      % Execução
                    </TableCell>
                    {podeGerenciar && (
                      <TableCell align="right" sx={{ fontWeight: 600 }}>
                        Ações
                      </TableCell>
                    )}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {matriz.isLoading ? (
                    [0, 1, 2].map((idx) => (
                      <TableRow key={idx}>
                        <TableCell colSpan={colSpanMatriz}>
                          <Skeleton height={36} />
                        </TableCell>
                      </TableRow>
                    ))
                  ) : linhasMatriz.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={colSpanMatriz}>
                        <Alert severity="info" sx={{ my: 1 }}>
                          Nenhuma unidade cadastrada para o planejamento anual de {ano}.
                        </Alert>
                      </TableCell>
                    </TableRow>
                  ) : (
                    linhasMatriz.map((linha) => (
                      <TableRow key={linha.filial_id} hover>
                        <TableCell>
                          <Typography variant="body2" sx={{ fontWeight: 600 }}>
                            {linha.filial_nome}
                          </Typography>
                          {linha.observacao && (
                            <Typography
                              variant="caption"
                              color="text.secondary"
                              sx={{ display: 'block' }}
                            >
                              {linha.observacao}
                            </Typography>
                          )}
                        </TableCell>
                        <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                          {formatarInteiro(linha.t1_realizado)} /{' '}
                          {formatarInteiro(linha.t1_planejado)}
                        </TableCell>
                        <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                          {formatarInteiro(linha.t2_realizado)} /{' '}
                          {formatarInteiro(linha.t2_planejado)}
                        </TableCell>
                        <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                          {formatarInteiro(linha.t3_realizado)} /{' '}
                          {formatarInteiro(linha.t3_planejado)}
                        </TableCell>
                        <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                          {formatarInteiro(linha.t4_realizado)} /{' '}
                          {formatarInteiro(linha.t4_planejado)}
                        </TableCell>
                        <TableCell
                          align="right"
                          sx={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}
                        >
                          {formatarInteiro(linha.total_realizado)} /{' '}
                          {formatarInteiro(linha.total_planejado)}
                        </TableCell>
                        <TableCell
                          align="right"
                          sx={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums', minWidth: 148 }}
                        >
                          {(() => {
                            const pct = Number(linha.percentual_execucao) || 0
                            const pctClamped = Math.min(100, Math.max(0, pct))
                            const corBarra = corExecucaoPercentual(pct)
                            return (
                              <Box
                                sx={{
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  justifyContent: 'flex-end',
                                  gap: 1.25,
                                  width: '100%',
                                }}
                              >
                                <LinearProgress
                                  variant="determinate"
                                  value={pctClamped}
                                  aria-label={`Execução de ${linha.filial_nome}`}
                                  sx={{
                                    flex: 1,
                                    minWidth: 64,
                                    maxWidth: 96,
                                    height: 7,
                                    borderRadius: 999,
                                    bgcolor: 'rgba(255, 255, 255, 0.08)',
                                    '& .MuiLinearProgress-bar': {
                                      borderRadius: 999,
                                      bgcolor: corBarra,
                                    },
                                  }}
                                />
                                <Typography
                                  component="span"
                                  variant="body2"
                                  sx={{
                                    fontWeight: 600,
                                    fontVariantNumeric: 'tabular-nums',
                                    minWidth: 48,
                                    textAlign: 'right',
                                  }}
                                >
                                  {formatarPercentual(linha.percentual_execucao)}
                                </Typography>
                              </Box>
                            )
                          })()}
                        </TableCell>
                        {podeGerenciar && (
                          <TableCell align="right">
                            <Button
                              size="small"
                              variant="outlined"
                              startIcon={<EditOutlinedIcon />}
                              onClick={() => {
                                setErroDialog(null)
                                setLinhaEditando(linha)
                              }}
                              sx={{ fontWeight: 600 }}
                            >
                              Editar metas
                            </Button>
                          </TableCell>
                        )}
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </TableContainer>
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
                  label="Trimestre"
                  size="small"
                  value={trimestreFiltro}
                  onChange={(e) => {
                    setTrimestreFiltro(e.target.value === '' ? '' : Number(e.target.value))
                    setPageCronograma(0)
                  }}
                  sx={{ minWidth: 180 }}
                >
                  <MenuItem value="">Todos</MenuItem>
                  {TRIMESTRES.map((t) => (
                    <MenuItem key={t.valor} value={t.valor}>
                      {t.rotulo}
                    </MenuItem>
                  ))}
                </TextField>

                <TextField
                  select
                  label="Filial"
                  size="small"
                  value={filialFiltro}
                  onChange={(e) => {
                    setFilialFiltro(e.target.value === '' ? '' : Number(e.target.value))
                    setPageCronograma(0)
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
                    setSituacaoFiltro(e.target.value as SituacaoCronograma | '')
                    setPageCronograma(0)
                  }}
                  sx={{ minWidth: 190 }}
                >
                  <MenuItem value="">Todas</MenuItem>
                  {SITUACOES_CRONOGRAMA.map((s) => (
                    <MenuItem key={s.valor} value={s.valor}>
                      {s.rotulo}
                    </MenuItem>
                  ))}
                </TextField>

                {temFiltroCronograma && (
                  <Button
                    size="small"
                    onClick={() => {
                      setTrimestreFiltro('')
                      setFilialFiltro('')
                      setSituacaoFiltro('')
                      setPageCronograma(0)
                    }}
                    sx={{ fontWeight: 600 }}
                  >
                    Limpar filtros
                  </Button>
                )}
              </Box>

              {podeGerenciar && (
                <Button
                  variant="contained"
                  startIcon={<AddOutlinedIcon />}
                  onClick={() => {
                    setErroDialog(null)
                    setDialogAgendarAberto(true)
                  }}
                  sx={{ fontWeight: 600 }}
                >
                  Agendar visita
                </Button>
              )}
            </Box>

            <Divider />

            {cronograma.error && (
              <Box sx={{ p: 2 }}>
                <Alert
                  severity="error"
                  action={
                    <Button color="inherit" size="small" onClick={() => void cronograma.refetch()}>
                      Tentar novamente
                    </Button>
                  }
                >
                  {extrairMensagemErro(
                    cronograma.error,
                    'Não foi possível carregar o cronograma de visitas.',
                  )}
                </Alert>
              </Box>
            )}

            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell sx={{ fontWeight: 600 }}>Filial</TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>Trimestre</TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>Período previsto</TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>Período realizado</TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      Dias úteis
                    </TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>Auditor líder</TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>Situação</TableCell>
                    {podeGerenciar && (
                      <TableCell align="right" sx={{ fontWeight: 600 }}>
                        Ações
                      </TableCell>
                    )}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {cronograma.isLoading ? (
                    [0, 1, 2].map((idx) => (
                      <TableRow key={idx}>
                        <TableCell colSpan={colSpanCronograma}>
                          <Skeleton height={36} />
                        </TableCell>
                      </TableRow>
                    ))
                  ) : itensCronograma.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={colSpanCronograma}>
                        <Alert severity="info" sx={{ my: 1 }}>
                          {temFiltroCronograma
                            ? 'Nenhuma visita encontrada com os filtros atuais.'
                            : `Nenhuma visita agendada para o exercício de ${ano}.`}
                        </Alert>
                      </TableCell>
                    </TableRow>
                  ) : (
                    itensCronograma.map((visita) => {
                      const meta = META_SITUACAO_CRONOGRAMA[visita.situacao]
                      return (
                        <TableRow key={visita.id} hover>
                          <TableCell>
                            <Typography variant="body2" sx={{ fontWeight: 600 }}>
                              {visita.filial_nome}
                            </Typography>
                            {visita.auditoria_id && visita.auditoria_codigo && (
                              <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                                Relatório:{' '}
                                <RouterLink
                                  to={`/auditorias/${visita.auditoria_id}`}
                                  style={{ color: '#38BDF8', fontWeight: 600, textDecoration: 'none' }}
                                >
                                  {visita.auditoria_codigo}
                                </RouterLink>
                              </Typography>
                            )}
                            {visita.observacao && (
                              <Typography
                                variant="caption"
                                color="text.secondary"
                                sx={{ display: 'block' }}
                              >
                                {visita.observacao}
                              </Typography>
                            )}
                          </TableCell>
                          <TableCell sx={{ fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}>
                            T{visita.trimestre}
                          </TableCell>
                          <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                            {formatarPeriodo(
                              visita.data_inicio_prevista,
                              visita.data_fim_prevista,
                            )}
                          </TableCell>
                          <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                            {formatarPeriodo(
                              visita.data_inicio_realizada,
                              visita.data_fim_realizada,
                            )}
                          </TableCell>
                          <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                            <Typography variant="body2" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                              {formatarInteiro(visita.dias_uteis_previstos)} prev.
                            </Typography>
                            <Typography
                              variant="caption"
                              color="text.secondary"
                              sx={{ display: 'block', fontVariantNumeric: 'tabular-nums' }}
                            >
                              {visita.dias_uteis_realizados != null
                                ? `${formatarInteiro(visita.dias_uteis_realizados)} real.`
                                : '— real.'}
                            </Typography>
                          </TableCell>
                          <TableCell>{visita.auditor_lider_nome ?? '—'}</TableCell>
                          <TableCell>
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
                          </TableCell>
                          {podeGerenciar && (
                            <TableCell align="right">
                              <Stack
                                direction="row"
                                spacing={1}
                                useFlexGap
                                sx={{ justifyContent: 'flex-end' }}
                              >
                                <Button
                                  size="small"
                                  variant="outlined"
                                  startIcon={<EditOutlinedIcon />}
                                  onClick={() => {
                                    setErroDialog(null)
                                    setVisitaEditando(visita)
                                  }}
                                  sx={{ fontWeight: 600 }}
                                >
                                  Atualizar
                                </Button>
                                <Button
                                  size="small"
                                  variant="outlined"
                                  color="error"
                                  startIcon={<DeleteOutlinedIcon />}
                                  onClick={() => {
                                    setErroDialog(null)
                                    setVisitaRemovendo(visita)
                                  }}
                                  sx={{ fontWeight: 600 }}
                                >
                                  Remover
                                </Button>
                              </Stack>
                            </TableCell>
                          )}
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
              count={totalCronograma}
              page={pageCronograma}
              onPageChange={(_, novaPage) => setPageCronograma(novaPage)}
              rowsPerPage={TAMANHO_PAGINA}
              rowsPerPageOptions={[TAMANHO_PAGINA]}
              labelDisplayedRows={({ from, to, count }) =>
                `${from}–${to} de ${count !== -1 ? count : `mais de ${to}`}`
              }
            />
          </Box>
        )}
      </Paper>

      <EditarMetasDialog
        key={linhaEditando ? `${ano}-${linhaEditando.filial_id}` : 'metas-fechado'}
        ano={ano}
        linha={linhaEditando}
        salvando={mutacaoSalvarMeta.isPending}
        erro={erroDialog}
        onLimparErro={() => setErroDialog(null)}
        onFechar={() => setLinhaEditando(null)}
        onSalvar={(filialId, body) => mutacaoSalvarMeta.mutate({ filialId, body })}
      />

      <AgendarVisitaDialog
        key={dialogAgendarAberto ? 'agendar-aberto' : 'agendar-fechado'}
        aberto={dialogAgendarAberto}
        filiais={listaFiliais}
        usuarios={listaUsuarios}
        salvando={mutacaoCriarVisita.isPending}
        erro={erroDialog}
        onLimparErro={() => setErroDialog(null)}
        onFechar={() => setDialogAgendarAberto(false)}
        onSalvar={(body) => mutacaoCriarVisita.mutate(body)}
      />

      <AtualizarVisitaDialog
        key={visitaEditando?.id ?? 'atualizar-fechado'}
        visita={visitaEditando}
        usuarios={listaUsuarios}
        salvando={mutacaoAtualizarVisita.isPending}
        erro={erroDialog}
        onLimparErro={() => setErroDialog(null)}
        onFechar={() => setVisitaEditando(null)}
        onSalvar={(visitaId, body) => mutacaoAtualizarVisita.mutate({ visitaId, body })}
      />

      <RemoverVisitaDialog
        visita={visitaRemovendo}
        removendo={mutacaoRemoverVisita.isPending}
        erro={erroDialog}
        onLimparErro={() => setErroDialog(null)}
        onFechar={() => setVisitaRemovendo(null)}
        onConfirmar={(visitaId) => mutacaoRemoverVisita.mutate(visitaId)}
      />
    </>
  )
}
