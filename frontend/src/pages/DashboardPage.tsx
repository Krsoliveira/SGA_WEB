import AccountBalanceWalletOutlinedIcon from '@mui/icons-material/AccountBalanceWalletOutlined'
import AddOutlinedIcon from '@mui/icons-material/AddOutlined'
import ArrowForwardOutlinedIcon from '@mui/icons-material/ArrowForwardOutlined'
import AssessmentOutlinedIcon from '@mui/icons-material/AssessmentOutlined'
import AssignmentOutlinedIcon from '@mui/icons-material/AssignmentOutlined'
import BusinessOutlinedIcon from '@mui/icons-material/BusinessOutlined'
import CategoryOutlinedIcon from '@mui/icons-material/CategoryOutlined'
import EditNoteOutlinedIcon from '@mui/icons-material/EditNoteOutlined'
import PendingActionsOutlinedIcon from '@mui/icons-material/PendingActionsOutlined'
import RateReviewOutlinedIcon from '@mui/icons-material/RateReviewOutlined'
import ScheduleOutlinedIcon from '@mui/icons-material/ScheduleOutlined'
import SearchOffOutlinedIcon from '@mui/icons-material/SearchOffOutlined'
import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined'
import TaskAltOutlinedIcon from '@mui/icons-material/TaskAltOutlined'
import VerifiedOutlinedIcon from '@mui/icons-material/VerifiedOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import InputAdornment from '@mui/material/InputAdornment'
import Link from '@mui/material/Link'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TablePagination from '@mui/material/TablePagination'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { alpha } from '@mui/material/styles'
import { useQuery } from '@tanstack/react-query'
import { useCallback, useState, type ReactNode } from 'react'
import { Link as RouterLink, useNavigate } from 'react-router-dom'
import { fetchDashboardResumo, listarAuditorias } from '../api/auditorias'
import { listarCategoriasAtivas, listarFiliaisAtivas } from '../api/cadastros'
import { useAuth } from '../auth/useAuth'
import { StatusDistribuicaoChart } from '../components/dashboard/StatusDistribuicaoChart'
import { NovaAuditoriaDialog } from '../components/NovaAuditoriaDialog'
import { StatusAuditoriaBadge } from '../components/StatusAuditoriaBadge'
import type { StatusAuditoria } from '../types/api'
import { TAMANHO_PAGINA_AUDITORIAS } from '../utils/auditoriasQuery'
import {
  formatarData,
  formatarInteiro,
  formatarMoedaBrl,
  formatarNota,
  formatarPercentual,
} from '../utils/formatacao'
import { metaStatusAuditoria } from '../utils/statusAuditoria'

type FiltroStatus = StatusAuditoria | 'TODOS'
type ChaveKpiEtapa = 'em_elaboracao' | 'pendente_revisao' | 'aprovado' | 'concluido'

interface ConfigSubcardEtapa {
  k: StatusAuditoria
  t: string
  c: ChaveKpiEtapa
  cor: string
  corTexto: string
  icone: ReactNode
}

const SUBCARDS_ETAPA: ConfigSubcardEtapa[] = [
  {
    k: 'EM_ELABORACAO',
    t: 'Em elaboração',
    c: 'em_elaboracao',
    cor: '#38BDF8',
    corTexto: '#7DD3FC',
    icone: <EditNoteOutlinedIcon fontSize="small" />,
  },
  {
    k: 'PENDENTE_REVISAO',
    t: 'Pendente de revisão',
    c: 'pendente_revisao',
    cor: '#F59E0B',
    corTexto: '#FCD34D',
    icone: <RateReviewOutlinedIcon fontSize="small" />,
  },
  {
    k: 'APROVADO',
    t: 'Aprovados',
    c: 'aprovado',
    cor: '#10B981',
    corTexto: '#6EE7B7',
    icone: <VerifiedOutlinedIcon fontSize="small" />,
  },
  {
    k: 'CONCLUIDO',
    t: 'Concluídos',
    c: 'concluido',
    cor: '#94A3B8',
    corTexto: '#CBD5E1',
    icone: <TaskAltOutlinedIcon fontSize="small" />,
  },
]

function obterEstiloNota(notaRaw: string | number): {
  bg: string
  corTexto: string
  borda: string
} {
  const valor = typeof notaRaw === 'string' ? Number(notaRaw) : notaRaw
  if (valor >= 4.0) {
    return {
      bg: 'rgba(16, 185, 129, 0.16)',
      corTexto: '#6EE7B7',
      borda: 'rgba(16, 185, 129, 0.28)',
    }
  }
  if (valor >= 3.0) {
    return {
      bg: 'rgba(245, 158, 11, 0.16)',
      corTexto: '#FCD34D',
      borda: 'rgba(245, 158, 11, 0.28)',
    }
  }
  return {
    bg: 'rgba(248, 113, 113, 0.16)',
    corTexto: '#FCA5A5',
    borda: 'rgba(248, 113, 113, 0.28)',
  }
}

function DashboardSkeleton() {
  return (
    <>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', lg: '340px 1fr' },
          gap: 2.5,
          mb: 3,
        }}
      >
        <Paper
          variant="outlined"
          sx={{
            p: 3,
            bgcolor: '#141923',
            borderRadius: '22px',
            border: '1px solid rgba(255, 255, 255, 0.08)',
          }}
        >
          <Stack spacing={2}>
            <Skeleton variant="rounded" width={160} height={32} />
            <Skeleton variant="rounded" width={120} height={54} />
            <Skeleton variant="rounded" width="100%" height={20} />
            <Skeleton variant="rounded" width="100%" height={76} />
            <Skeleton variant="rounded" width="100%" height={42} />
          </Stack>
        </Paper>

        <Paper
          variant="outlined"
          sx={{
            p: 2.5,
            bgcolor: '#141923',
            borderRadius: '22px',
            border: '1px solid rgba(255, 255, 255, 0.08)',
          }}
        >
          <Skeleton variant="rounded" width={220} height={24} sx={{ mb: 2 }} />
          <Box
            sx={{
              display: 'grid',
              gap: 2,
              gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' },
              mb: 2,
            }}
          >
            {[0, 1, 2].map((idx) => (
              <Skeleton key={idx} variant="rounded" height={210} sx={{ borderRadius: '16px' }} />
            ))}
          </Box>
          <Box
            sx={{
              display: 'grid',
              gap: 1.5,
              gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(5, 1fr)' },
            }}
          >
            {[0, 1, 2, 3, 4].map((idx) => (
              <Skeleton key={idx} variant="rounded" height={96} sx={{ borderRadius: '14px' }} />
            ))}
          </Box>
        </Paper>
      </Box>

      <Paper
        variant="outlined"
        sx={{
          p: 2.5,
          bgcolor: '#141923',
          borderRadius: '22px',
          border: '1px solid rgba(255, 255, 255, 0.08)',
        }}
      >
        <Stack spacing={1.5}>
          <Skeleton variant="rounded" height={40} />
          {[0, 1, 2, 3, 4].map((idx) => (
            <Skeleton key={idx} variant="rounded" height={42} />
          ))}
        </Stack>
      </Paper>
    </>
  )
}

export function DashboardPage() {
  const { token, usuario } = useAuth()
  const navigate = useNavigate()
  const [filtroStatus, setFiltroStatus] = useState<FiltroStatus>('TODOS')
  const [page, setPage] = useState(0)
  const [filialId, setFilialId] = useState<number | ''>('')
  const [categoriaId, setCategoriaId] = useState<number | ''>('')
  const [buscaRascunho, setBuscaRascunho] = useState('')
  const [busca, setBusca] = useState('')
  const [dialogNova, setDialogNova] = useState(false)

  const podeCriarAuditoria =
    !usuario ||
    usuario.role === 'ADMIN' ||
    usuario.role === 'MANAGER' ||
    usuario.role === 'AUDITOR'

  const resumo = useQuery({
    queryKey: ['resumo'],
    queryFn: () => fetchDashboardResumo(token!),
    enabled: !!token,
  })

  const filiais = useQuery({
    queryKey: ['filiais', 'ativas'],
    queryFn: () => listarFiliaisAtivas(token!),
    enabled: !!token,
    staleTime: 5 * 60_000,
  })
  const categorias = useQuery({
    queryKey: ['categorias', 'ativas'],
    queryFn: () => listarCategoriasAtivas(token!),
    enabled: !!token,
    staleTime: 5 * 60_000,
  })

  const lista = useQuery({
    queryKey: ['lista', page, filtroStatus, filialId, categoriaId, busca],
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

  const selecionarStatus = (status: string) => {
    const proximo = (status || 'TODOS') as FiltroStatus
    setFiltroStatus(proximo)
    setPage(0)
  }

  const temFiltroAvancado =
    filtroStatus !== 'TODOS' || filialId !== '' || categoriaId !== '' || busca !== ''

  const carregandoInicial =
    resumo.isLoading || lista.isLoading || filiais.isLoading || categorias.isLoading

  if (carregandoInicial && !lista.data && !resumo.data) {
    return <DashboardSkeleton />
  }

  const itens = lista.data?.items ?? []
  const total = lista.data?.total ?? 0
  const resumoAtual = {
    total: resumo.data?.total ?? 0,
    em_elaboracao: resumo.data?.em_elaboracao ?? 0,
    pendente_revisao: resumo.data?.pendente_revisao ?? 0,
    aprovado: resumo.data?.aprovado ?? 0,
    concluido: resumo.data?.concluido ?? 0,
  }
  const emAndamento = resumoAtual.em_elaboracao + resumoAtual.pendente_revisao
  const totalFiliaisAtivas = filiais.data?.total ?? filiais.data?.items.length ?? 0
  const totalCategoriasAtivas = categorias.data?.total ?? categorias.data?.items.length ?? 0

  return (
    <>
      {(resumo.error || lista.error) && (
        <Alert severity="error" sx={{ mb: 2.5 }}>
          Falha ao carregar dados do painel.
        </Alert>
      )}

      {/* Bloco Superior em Bento Grid */}
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', lg: '340px 1fr' },
          gap: 2.5,
          mb: 3,
          alignItems: 'stretch',
        }}
      >
        {/* Card Hero à esquerda (estilo Atmospheric Glass) */}
        <Card
          variant="outlined"
          sx={{
            position: 'relative',
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column',
            bgcolor: '#141923',
            borderRadius: '22px',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            backgroundImage:
              'radial-gradient(circle at 80% 35%, rgba(56, 189, 248, 0.22), rgba(30, 64, 175, 0.10) 45%, transparent 72%)',
          }}
        >
          <CardContent
            sx={{
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
              gap: 2.5,
              p: 3,
              '&:last-child': { pb: 3 },
            }}
          >
            <Box>
              <Box
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 1.5,
                  mb: 2.5,
                }}
              >
                <Box
                  aria-hidden
                  sx={{
                    width: 46,
                    height: 46,
                    borderRadius: '14px',
                    display: 'grid',
                    placeItems: 'center',
                    bgcolor: 'rgba(56, 189, 248, 0.14)',
                    border: '1px solid rgba(56, 189, 248, 0.30)',
                    color: '#38BDF8',
                    boxShadow: '0 0 24px rgba(56, 189, 248, 0.20)',
                  }}
                >
                  <AssessmentOutlinedIcon />
                </Box>
                {filtroStatus !== 'TODOS' && (
                  <Button
                    size="small"
                    onClick={() => selecionarStatus('TODOS')}
                    sx={{
                      color: '#7DD3FC',
                      fontWeight: 600,
                      fontSize: '0.75rem',
                      px: 1.25,
                      borderRadius: '999px',
                      bgcolor: 'rgba(56, 189, 248, 0.10)',
                      '&:hover': { bgcolor: 'rgba(56, 189, 248, 0.18)' },
                    }}
                  >
                    Ver todas
                  </Button>
                )}
              </Box>

              <Typography variant="overline" sx={{ color: '#7DD3FC', display: 'block', mb: 0.25 }}>
                Painel Operacional
              </Typography>
              <Typography variant="h4" component="h1" sx={{ fontWeight: 700, color: '#F8FAFC' }}>
                Auditorias
              </Typography>

              <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1.25, mt: 2 }}>
                <Typography
                  sx={{
                    fontSize: '2.75rem',
                    fontWeight: 700,
                    lineHeight: 1.05,
                    letterSpacing: '-0.03em',
                    fontVariantNumeric: 'tabular-nums',
                    color: '#F8FAFC',
                  }}
                >
                  {formatarInteiro(resumoAtual.total)}
                </Typography>
                <Typography variant="body2" sx={{ color: '#94A3B8', fontWeight: 600 }}>
                  relatórios no ciclo
                </Typography>
              </Box>

              <Typography variant="body2" sx={{ color: 'text.secondary', mt: 1 }}>
                Visão executiva do ciclo de auditorias, pendências e recuperações financeiras.
              </Typography>
            </Box>

            <Box>
              <Divider sx={{ borderColor: 'rgba(255, 255, 255, 0.08)', mb: 2 }} />

              <Stack spacing={1.25} sx={{ mb: 2.5 }}>
                <Box
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 1,
                  }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, color: '#94A3B8' }}>
                    <ScheduleOutlinedIcon sx={{ fontSize: 17, color: '#38BDF8' }} />
                    <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                      Em andamento
                    </Typography>
                  </Box>
                  <Typography
                    variant="body2"
                    sx={{ fontWeight: 700, color: '#F8FAFC', fontVariantNumeric: 'tabular-nums' }}
                  >
                    {formatarInteiro(emAndamento)}
                  </Typography>
                </Box>

                <Box
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 1,
                  }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, color: '#94A3B8' }}>
                    <BusinessOutlinedIcon sx={{ fontSize: 17, color: '#7DD3FC' }} />
                    <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                      Unidades ativas
                    </Typography>
                  </Box>
                  <Typography
                    variant="body2"
                    sx={{ fontWeight: 700, color: '#F8FAFC', fontVariantNumeric: 'tabular-nums' }}
                  >
                    {formatarInteiro(totalFiliaisAtivas)}
                  </Typography>
                </Box>

                <Box
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 1,
                  }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, color: '#94A3B8' }}>
                    <CategoryOutlinedIcon sx={{ fontSize: 17, color: '#6EE7B7' }} />
                    <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                      Categorias de POP
                    </Typography>
                  </Box>
                  <Typography
                    variant="body2"
                    sx={{ fontWeight: 700, color: '#F8FAFC', fontVariantNumeric: 'tabular-nums' }}
                  >
                    {formatarInteiro(totalCategoriasAtivas)}
                  </Typography>
                </Box>
              </Stack>

              {podeCriarAuditoria && (
                <Button
                  variant="contained"
                  fullWidth
                  startIcon={<AddOutlinedIcon />}
                  onClick={() => setDialogNova(true)}
                  sx={{
                    fontWeight: 600,
                    py: 1.15,
                    borderRadius: '12px',
                    boxShadow: '0 8px 20px rgba(30, 64, 175, 0.35)',
                  }}
                >
                  Nova auditoria
                </Button>
              )}
            </Box>
          </CardContent>
        </Card>

        {/* Painel Bento "Destaques da Operação" à direita */}
        <Paper
          variant="outlined"
          sx={{
            p: 2.5,
            bgcolor: '#141923',
            borderRadius: '22px',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            display: 'flex',
            flexDirection: 'column',
            gap: 2,
          }}
        >
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: 1,
            }}
          >
            <Box>
              <Typography variant="subtitle1" sx={{ fontWeight: 700, color: '#F8FAFC' }}>
                Destaques da Operação
              </Typography>
              <Typography variant="caption" sx={{ color: 'text.secondary' }}>
                Distribuição do fluxo, taxa de conclusão e recuperação financeira
              </Typography>
            </Box>
          </Box>

          {/* Linha superior: 3 cards gráficos luminosos */}
          <Box
            sx={{
              display: 'grid',
              gap: 2,
              gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' },
              alignItems: 'stretch',
            }}
          >
            <StatusDistribuicaoChart
              resumo={resumoAtual}
              statusAtivo={filtroStatus}
              onSelecionarStatus={selecionarStatus}
            />

            {/* Card 3 — Recuperação Financeira (estilo Sunrise & Sunset) */}
            <Card
              variant="outlined"
              sx={{
                height: '100%',
                display: 'flex',
                flexDirection: 'column',
                bgcolor: '#0F131C',
                borderRadius: '16px',
                border: '1px solid rgba(255, 255, 255, 0.06)',
                backgroundImage:
                  'radial-gradient(circle at 50% 88%, rgba(245, 158, 11, 0.16), transparent 65%)',
              }}
            >
              <CardActionArea
                onClick={() => navigate('/gestao/pendencias?aba=recuperacoes')}
                sx={{ flex: 1, display: 'flex', alignItems: 'stretch', height: '100%' }}
              >
                <CardContent
                  sx={{
                    flex: 1,
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: 1.25,
                    p: 2,
                    '&:last-child': { pb: 2 },
                  }}
                >
                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'flex-start',
                      justifyContent: 'space-between',
                      gap: 1,
                    }}
                  >
                    <Box>
                      <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#F8FAFC' }}>
                        Total recuperado
                      </Typography>
                      <Typography
                        variant="caption"
                        sx={{ color: 'text.secondary', display: 'block' }}
                      >
                        Impacto financeiro auditado
                      </Typography>
                    </Box>
                    <Box
                      aria-hidden
                      sx={{
                        width: 32,
                        height: 32,
                        borderRadius: '10px',
                        display: 'grid',
                        placeItems: 'center',
                        bgcolor: 'rgba(245, 158, 11, 0.16)',
                        color: '#FBBF24',
                        flexShrink: 0,
                      }}
                    >
                      <AccountBalanceWalletOutlinedIcon fontSize="small" />
                    </Box>
                  </Box>

                  {/* Arco semicircular pontilhado dourado estilo Sunrise & Sunset */}
                  <Box
                    sx={{
                      position: 'relative',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      my: 0.25,
                    }}
                  >
                    <svg
                      width={210}
                      height={94}
                      viewBox="0 0 210 94"
                      aria-hidden="true"
                    >
                      <defs>
                        <radialGradient id="sga-amber-glow" cx="50%" cy="85%" r="55%">
                          <stop offset="0%" stopColor="#F59E0B" stopOpacity="0.32" />
                          <stop offset="100%" stopColor="#F59E0B" stopOpacity="0" />
                        </radialGradient>
                      </defs>
                      <ellipse cx={105} cy={82} rx={78} ry={40} fill="url(#sga-amber-glow)" />
                      <path
                        d="M 24 82 A 81 70 0 0 1 186 82"
                        fill="none"
                        stroke="#F59E0B"
                        strokeWidth={2}
                        strokeDasharray="4 6"
                        strokeLinecap="round"
                        opacity={0.85}
                      />
                      <line
                        x1={14}
                        y1={82}
                        x2={196}
                        y2={82}
                        stroke="rgba(255,255,255,0.12)"
                        strokeWidth={1}
                      />
                      <circle cx={105} cy={12} r={5.5} fill="#FBBF24" />
                      <circle cx={105} cy={12} r={10} fill="rgba(251, 191, 36, 0.24)" />
                    </svg>

                    <Typography
                      variant="h5"
                      sx={{
                        fontWeight: 700,
                        fontVariantNumeric: 'tabular-nums',
                        color: '#FDE68A',
                        mt: -2.25,
                        textAlign: 'center',
                      }}
                    >
                      {formatarMoedaBrl(resumo.data?.total_recuperado ?? 0)}
                    </Typography>
                  </Box>

                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      pt: 1,
                      borderTop: '1px solid rgba(255, 255, 255, 0.06)',
                    }}
                  >
                    <Typography
                      variant="caption"
                      sx={{
                        color: '#FCD34D',
                        fontWeight: 600,
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 0.5,
                      }}
                    >
                      Ver recuperações financeiras
                      <ArrowForwardOutlinedIcon sx={{ fontSize: 14 }} />
                    </Typography>
                  </Box>
                </CardContent>
              </CardActionArea>
            </Card>
          </Box>

          {/* Linha inferior: subcards escuros #0F131C (4 etapas + Pendências em aberto) */}
          <Box
            sx={{
              display: 'grid',
              gap: 1.5,
              gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(5, 1fr)' },
            }}
          >
            {SUBCARDS_ETAPA.map(({ k, t, c, cor, corTexto, icone }) => {
              const valor = resumoAtual[c]
              const ativo = filtroStatus === k
              const percentual = resumoAtual.total > 0 ? (valor / resumoAtual.total) * 100 : 0
              return (
                <Card
                  key={k}
                  variant="outlined"
                  sx={{
                    bgcolor: '#0F131C',
                    borderRadius: '14px',
                    border: '1px solid',
                    borderColor: ativo ? '#38BDF8' : 'rgba(255, 255, 255, 0.06)',
                    boxShadow: ativo
                      ? '0 0 0 1px rgba(56, 189, 248, 0.45), 0 8px 20px rgba(56, 189, 248, 0.14)'
                      : 'none',
                    transition: 'border-color 150ms ease, box-shadow 150ms ease',
                  }}
                >
                  <CardActionArea
                    aria-pressed={ativo}
                    onClick={() => selecionarStatus(ativo ? 'TODOS' : k)}
                    sx={{ height: '100%' }}
                  >
                    <CardContent
                      sx={{
                        p: 1.75,
                        '&:last-child': { pb: 1.75 },
                        display: 'flex',
                        flexDirection: 'column',
                        justifyContent: 'space-between',
                        gap: 1.25,
                        height: '100%',
                      }}
                    >
                      <Box
                        sx={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: 0.75,
                        }}
                      >
                        <Typography
                          variant="caption"
                          sx={{
                            fontWeight: 600,
                            color: ativo ? '#7DD3FC' : 'text.secondary',
                          }}
                        >
                          {t}
                        </Typography>
                        <Box
                          aria-hidden
                          sx={{
                            width: 28,
                            height: 28,
                            borderRadius: '8px',
                            display: 'grid',
                            placeItems: 'center',
                            bgcolor: alpha(cor, 0.16),
                            color: cor,
                            flexShrink: 0,
                          }}
                        >
                          {icone}
                        </Box>
                      </Box>

                      <Box
                        sx={{
                          display: 'flex',
                          alignItems: 'baseline',
                          justifyContent: 'space-between',
                          gap: 1,
                        }}
                      >
                        <Typography
                          variant="h5"
                          sx={{
                            fontWeight: 700,
                            fontVariantNumeric: 'tabular-nums',
                            color: '#F8FAFC',
                          }}
                        >
                          {formatarInteiro(valor)}
                        </Typography>
                        <Typography
                          variant="caption"
                          sx={{
                            fontWeight: 600,
                            fontVariantNumeric: 'tabular-nums',
                            color: ativo ? '#38BDF8' : corTexto,
                          }}
                        >
                          {formatarPercentual(percentual)}
                        </Typography>
                      </Box>
                    </CardContent>
                  </CardActionArea>
                </Card>
              )
            })}

            {/* Subcard Pendências em aberto */}
            <Card
              variant="outlined"
              sx={{
                bgcolor: '#0F131C',
                borderRadius: '14px',
                border: '1px solid rgba(245, 158, 11, 0.22)',
                backgroundImage:
                  'radial-gradient(circle at 100% 0%, rgba(245, 158, 11, 0.10), transparent 65%)',
              }}
            >
              <CardActionArea
                onClick={() => navigate('/gestao/pendencias')}
                sx={{ height: '100%' }}
              >
                <CardContent
                  sx={{
                    p: 1.75,
                    '&:last-child': { pb: 1.75 },
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: 1.25,
                    height: '100%',
                  }}
                >
                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 0.75,
                    }}
                  >
                    <Typography variant="caption" sx={{ fontWeight: 600, color: '#FCD34D' }}>
                      Pendências em aberto
                    </Typography>
                    <Box
                      aria-hidden
                      sx={{
                        width: 28,
                        height: 28,
                        borderRadius: '8px',
                        display: 'grid',
                        placeItems: 'center',
                        bgcolor: 'rgba(245, 158, 11, 0.16)',
                        color: '#F59E0B',
                        flexShrink: 0,
                      }}
                    >
                      <PendingActionsOutlinedIcon fontSize="small" />
                    </Box>
                  </Box>

                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'baseline',
                      justifyContent: 'space-between',
                      gap: 0.75,
                    }}
                  >
                    <Typography
                      variant="h5"
                      sx={{
                        fontWeight: 700,
                        fontVariantNumeric: 'tabular-nums',
                        color: '#FCD34D',
                      }}
                    >
                      {formatarInteiro(resumo.data?.pendencias_abertas ?? 0)}
                    </Typography>
                    <Typography
                      variant="caption"
                      sx={{
                        color: 'text.secondary',
                        fontWeight: 600,
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 0.25,
                      }}
                    >
                      Ver
                      <ArrowForwardOutlinedIcon sx={{ fontSize: 13 }} />
                    </Typography>
                  </Box>
                </CardContent>
              </CardActionArea>
            </Card>
          </Box>
        </Paper>
      </Box>

      {/* Bloco Inferior Bento — Tabela de Auditorias */}
      <Paper
        variant="outlined"
        sx={{
          overflow: 'hidden',
          bgcolor: '#141923',
          borderRadius: '22px',
          border: '1px solid rgba(255, 255, 255, 0.08)',
        }}
      >
        <Box
          sx={{
            p: 2.25,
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
            sx={{
              minWidth: 200,
              '& .MuiOutlinedInput-root': {
                bgcolor: '#0F131C',
                borderRadius: '12px',
              },
            }}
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
            sx={{
              minWidth: 200,
              '& .MuiOutlinedInput-root': {
                bgcolor: '#0F131C',
                borderRadius: '12px',
              },
            }}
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
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchOutlinedIcon fontSize="small" sx={{ color: '#94A3B8' }} />
                  </InputAdornment>
                ),
              },
            }}
            sx={{
              flex: 1,
              minWidth: 220,
              '& .MuiOutlinedInput-root': {
                bgcolor: '#0F131C',
                borderRadius: '999px',
              },
            }}
          />

          <Button
            variant="outlined"
            onClick={aplicarBusca}
            sx={{
              height: 40,
              px: 2.5,
              borderRadius: '999px',
              fontWeight: 600,
              borderColor: 'rgba(255, 255, 255, 0.14)',
              color: '#F8FAFC',
              '&:hover': {
                borderColor: '#38BDF8',
                bgcolor: 'rgba(56, 189, 248, 0.10)',
              },
            }}
          >
            Buscar
          </Button>

          {temFiltroAvancado && (
            <Button
              size="small"
              onClick={limparFiltros}
              sx={{ height: 40, fontWeight: 600, color: '#7DD3FC' }}
            >
              Limpar filtros
              {filtroStatus !== 'TODOS' ? ` (${metaStatusAuditoria(filtroStatus).rotulo})` : ''}
            </Button>
          )}
        </Box>

        <Divider sx={{ borderColor: 'rgba(255, 255, 255, 0.07)' }} />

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
                [0, 1, 2, 3, 4].map((idx) => (
                  <TableRow key={idx}>
                    <TableCell colSpan={7}>
                      <Skeleton variant="rounded" height={34} />
                    </TableCell>
                  </TableRow>
                ))
              ) : itens.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} sx={{ py: 5 }}>
                    <Box
                      sx={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        textAlign: 'center',
                        gap: 1.25,
                        maxWidth: 420,
                        mx: 'auto',
                      }}
                    >
                      <Box
                        aria-hidden
                        sx={{
                          width: 48,
                          height: 48,
                          borderRadius: '50%',
                          display: 'grid',
                          placeItems: 'center',
                          bgcolor: 'rgba(56, 189, 248, 0.12)',
                          color: '#38BDF8',
                        }}
                      >
                        {temFiltroAvancado ? (
                          <SearchOffOutlinedIcon />
                        ) : (
                          <AssignmentOutlinedIcon />
                        )}
                      </Box>
                      <Typography variant="subtitle1" sx={{ fontWeight: 600, color: '#F8FAFC' }}>
                        {temFiltroAvancado
                          ? 'Nenhuma auditoria encontrada com os filtros atuais'
                          : 'Nenhuma auditoria registrada ainda'}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        {temFiltroAvancado
                          ? 'Ajuste os critérios selecionados ou limpe os filtros para visualizar todos os relatórios.'
                          : 'Inicie a primeira auditoria para acompanhar o cumprimento dos POPs e gerar relatórios.'}
                      </Typography>
                      {temFiltroAvancado ? (
                        <Button
                          variant="outlined"
                          size="small"
                          onClick={limparFiltros}
                          sx={{ mt: 0.5, fontWeight: 600 }}
                        >
                          Limpar filtros
                        </Button>
                      ) : (
                        <Button
                          variant="contained"
                          size="small"
                          startIcon={<AddOutlinedIcon />}
                          onClick={() => setDialogNova(true)}
                          sx={{ mt: 0.5, fontWeight: 600 }}
                        >
                          Nova auditoria
                        </Button>
                      )}
                    </Box>
                  </TableCell>
                </TableRow>
              ) : (
                itens.map((a) => {
                  const estiloNota = a.nota_final != null ? obterEstiloNota(a.nota_final) : null
                  return (
                    <TableRow
                      key={a.id}
                      hover
                      sx={{ cursor: 'pointer' }}
                      onClick={() => navigate(`/auditorias/${a.id}`)}
                    >
                      <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                        <Link
                          component={RouterLink}
                          to={`/auditorias/${a.id}`}
                          underline="hover"
                          onClick={(e) => e.stopPropagation()}
                          sx={{
                            color: '#38BDF8',
                            fontWeight: 600,
                            fontVariantNumeric: 'tabular-nums',
                          }}
                        >
                          {a.codigo_relatorio}
                        </Link>
                      </TableCell>
                      <TableCell>{a.filial_nome}</TableCell>
                      <TableCell>{a.categoria_nome}</TableCell>
                      <TableCell>{a.realizado_por_nome}</TableCell>
                      <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                        {formatarData(a.data_inicio)}
                      </TableCell>
                      <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
                        {a.nota_final != null && estiloNota ? (
                          <Box
                            component="span"
                            sx={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              px: 1,
                              py: 0.25,
                              borderRadius: '8px',
                              bgcolor: estiloNota.bg,
                              border: `1px solid ${estiloNota.borda}`,
                              color: estiloNota.corTexto,
                              fontWeight: 700,
                              fontSize: '0.8125rem',
                              fontVariantNumeric: 'tabular-nums',
                              minWidth: 42,
                            }}
                          >
                            {formatarNota(a.nota_final)}
                          </Box>
                        ) : (
                          '—'
                        )}
                      </TableCell>
                      <TableCell>
                        <StatusAuditoriaBadge status={a.status} />
                      </TableCell>
                    </TableRow>
                  )
                })
              )}
            </TableBody>
          </Table>
        </TableContainer>

        <Divider sx={{ borderColor: 'rgba(255, 255, 255, 0.07)' }} />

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
    </>
  )
}
