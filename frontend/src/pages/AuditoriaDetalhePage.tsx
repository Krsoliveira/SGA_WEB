import ArrowBackOutlinedIcon from '@mui/icons-material/ArrowBackOutlined'
import AssignmentTurnedInOutlinedIcon from '@mui/icons-material/AssignmentTurnedInOutlined'
import AttachFileOutlinedIcon from '@mui/icons-material/AttachFileOutlined'
import ChecklistOutlinedIcon from '@mui/icons-material/ChecklistOutlined'
import CompareArrowsOutlinedIcon from '@mui/icons-material/CompareArrowsOutlined'
import DashboardOutlinedIcon from '@mui/icons-material/DashboardOutlined'
import PictureAsPdfOutlinedIcon from '@mui/icons-material/PictureAsPdfOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import LinearProgress from '@mui/material/LinearProgress'
import Paper from '@mui/material/Paper'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import Step from '@mui/material/Step'
import StepLabel from '@mui/material/StepLabel'
import Stepper from '@mui/material/Stepper'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link as RouterLink, useParams } from 'react-router-dom'
import { baixarPdfAuditoria, obterAuditoria } from '../api/auditorias'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { AnexosAuditoriaSection } from '../components/auditoria/AnexosAuditoriaSection'
import { AtividadesAuditoriaSection } from '../components/auditoria/AtividadesAuditoriaSection'
import { CapaEquipeSection } from '../components/auditoria/CapaEquipeSection'
import { ComparativoVisitaSection } from '../components/auditoria/ComparativoVisitaSection'
import { IncluirAtividadesCatalogoSection } from '../components/auditoria/IncluirAtividadesCatalogoSection'
import { NovaAtividadeForm } from '../components/auditoria/NovaAtividadeForm'
import { PendenciasRecuperacoesAuditoriaSection } from '../components/auditoria/PendenciasRecuperacoesAuditoriaSection'
import { PlanoAcaoSection } from '../components/auditoria/PlanoAcaoSection'
import { WorkflowAuditoriaSection } from '../components/auditoria/WorkflowAuditoriaSection'
import { StatusAuditoriaBadge } from '../components/StatusAuditoriaBadge'
import type { StatusAuditoria } from '../types/api'
import { salvarBlobComoArquivo } from '../utils/download'
import { formatarData, formatarInteiro, formatarNota, formatarPercentual } from '../utils/formatacao'

const ETAPAS_WORKFLOW: { status: StatusAuditoria; rotulo: string }[] = [
  { status: 'EM_ELABORACAO', rotulo: 'Em elaboração' },
  { status: 'PENDENTE_REVISAO', rotulo: 'Pendente de revisão' },
  { status: 'APROVADO', rotulo: 'Aprovado' },
  { status: 'CONCLUIDO', rotulo: 'Concluído' },
]

function indiceEtapaWorkflow(status: StatusAuditoria): number {
  if (status === 'CONCLUIDO') return ETAPAS_WORKFLOW.length
  const idx = ETAPAS_WORKFLOW.findIndex((etapa) => etapa.status === status)
  return idx >= 0 ? idx : 0
}

function estiloNotaFinal(notaRaw: string | number): {
  bg: string
  corTexto: string
  borda: string
} {
  const valor = typeof notaRaw === 'string' ? Number(notaRaw) : notaRaw
  if (valor >= 4.0) {
    return {
      bg: 'rgba(16, 185, 129, 0.16)',
      corTexto: '#6EE7B7',
      borda: 'rgba(16, 185, 129, 0.32)',
    }
  }
  if (valor >= 3.0) {
    return {
      bg: 'rgba(245, 158, 11, 0.16)',
      corTexto: '#FCD34D',
      borda: 'rgba(245, 158, 11, 0.32)',
    }
  }
  return {
    bg: 'rgba(248, 113, 113, 0.16)',
    corTexto: '#FCA5A5',
    borda: 'rgba(248, 113, 113, 0.32)',
  }
}

function AuditoriaDetalheSkeleton() {
  return (
    <>
      <Skeleton variant="rounded" width={140} height={30} sx={{ mb: 2 }} />
      <Paper
        variant="outlined"
        sx={{
          p: { xs: 2, sm: 3 },
          mb: 3,
          bgcolor: '#141923',
          borderRadius: '20px',
          border: '1px solid rgba(255, 255, 255, 0.08)',
        }}
      >
        <Stack spacing={2.5}>
          <Box
            sx={{
              display: 'flex',
              flexDirection: { xs: 'column', sm: 'row' },
              justifyContent: 'space-between',
              gap: 2,
            }}
          >
            <Skeleton variant="rounded" width={260} height={36} />
            <Skeleton variant="rounded" width={190} height={36} />
          </Box>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' },
              gap: 2,
            }}
          >
            {[0, 1, 2, 3].map((idx) => (
              <Skeleton key={idx} variant="rounded" height={44} />
            ))}
          </Box>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: '2fr 1fr' },
              gap: 2,
            }}
          >
            <Skeleton variant="rounded" height={72} />
            <Skeleton variant="rounded" height={72} />
          </Box>
        </Stack>
      </Paper>
      <Skeleton variant="rounded" height={48} sx={{ mb: 2 }} />
      <Skeleton variant="rounded" height={120} sx={{ mb: 2 }} />
      <Skeleton variant="rounded" height={240} />
    </>
  )
}

export function AuditoriaDetalhePage() {
  const { id } = useParams()
  const auditoriaId = Number(id)
  const idInvalido = !Number.isFinite(auditoriaId) || auditoriaId <= 0
  const { token, usuario } = useAuth()
  const [abaAtiva, setAbaAtiva] = useState(0)
  const [baixandoPdf, setBaixandoPdf] = useState(false)
  const [erroPdf, setErroPdf] = useState<string | null>(null)

  const detalhe = useQuery({
    queryKey: ['auditoria', auditoriaId],
    queryFn: () => obterAuditoria(token!, auditoriaId),
    enabled: !!token && !idInvalido,
  })

  if (idInvalido) {
    return (
      <>
        <Alert severity="warning">Identificador de auditoria inválido.</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Voltar ao painel
        </Button>
      </>
    )
  }

  if (detalhe.isLoading) {
    return <AuditoriaDetalheSkeleton />
  }

  if (detalhe.error || !detalhe.data) {
    return (
      <>
        <Alert severity="error">Não foi possível carregar esta auditoria.</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Voltar ao painel
        </Button>
      </>
    )
  }

  const a = detalhe.data
  const totalAtividades = a.atividades.length
  const atividadesAvaliadas = a.atividades.filter((at) => at.situacao !== 'PENDENTE').length
  const percentualAvaliadas =
    totalAtividades > 0 ? (atividadesAvaliadas / totalAtividades) * 100 : 0
  const corNota = a.nota_final != null ? estiloNotaFinal(a.nota_final) : null
  const etapaAtiva = indiceEtapaWorkflow(a.status)

  async function aoBaixarPdf() {
    if (!token) return
    setErroPdf(null)
    setBaixandoPdf(true)
    try {
      const blob = await baixarPdfAuditoria(token, a.id)
      salvarBlobComoArquivo(blob, `Relatorio-${a.codigo_relatorio}.pdf`)
    } catch (err) {
      const msg =
        err instanceof ApiError && err.message ? err.message : 'Falha ao gerar o PDF executivo.'
      setErroPdf(msg)
    } finally {
      setBaixandoPdf(false)
    }
  }

  return (
    <>
      <Button
        component={RouterLink}
        to="/"
        size="small"
        startIcon={<ArrowBackOutlinedIcon fontSize="small" />}
        sx={{ mb: 2, fontWeight: 600 }}
      >
        Voltar ao painel
      </Button>

      {erroPdf && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErroPdf(null)}>
          {erroPdf}
        </Alert>
      )}

      {/* Header Executivo */}
      <Paper
        variant="outlined"
        sx={{
          p: { xs: 2, sm: 3 },
          mb: 3,
          position: 'relative',
          overflow: 'hidden',
          bgcolor: '#141923',
          borderRadius: '20px',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          backgroundImage:
            'radial-gradient(circle at 90% 82%, rgba(56, 189, 248, 0.18), rgba(30, 64, 175, 0.08) 38%, transparent 68%)',
        }}
      >
        <Box
          sx={{
            display: 'flex',
            flexDirection: { xs: 'column', sm: 'row' },
            alignItems: { sm: 'center' },
            justifyContent: 'space-between',
            gap: 2,
            mb: 2.5,
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap' }}>
            <Typography
              variant="h4"
              component="h1"
              sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: '#F8FAFC' }}
            >
              Relatório {a.codigo_relatorio}
            </Typography>
            <StatusAuditoriaBadge status={a.status} />
          </Box>
          <Button
            variant="outlined"
            size="small"
            startIcon={<PictureAsPdfOutlinedIcon />}
            disabled={baixandoPdf || !token}
            onClick={() => void aoBaixarPdf()}
            sx={{
              fontWeight: 600,
              alignSelf: { xs: 'flex-start', sm: 'auto' },
              borderRadius: '10px',
              borderColor: 'rgba(255, 255, 255, 0.16)',
              color: '#F8FAFC',
              '&:hover': {
                borderColor: '#38BDF8',
                bgcolor: 'rgba(56, 189, 248, 0.10)',
              },
            }}
          >
            {baixandoPdf ? 'Gerando PDF...' : 'Baixar PDF Executivo'}
          </Button>
        </Box>

        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' },
            gap: 1.5,
            mb: 2.5,
          }}
        >
          <Box
            sx={{
              bgcolor: '#0F131C',
              borderRadius: '14px',
              border: '1px solid rgba(255, 255, 255, 0.06)',
              px: 2,
              py: 1.5,
            }}
          >
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
              Filial
            </Typography>
            <Typography variant="body2" sx={{ fontWeight: 600, color: '#F8FAFC', mt: 0.25 }}>
              {a.filial_nome}
            </Typography>
          </Box>
          <Box
            sx={{
              bgcolor: '#0F131C',
              borderRadius: '14px',
              border: '1px solid rgba(255, 255, 255, 0.06)',
              px: 2,
              py: 1.5,
            }}
          >
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
              Categoria
            </Typography>
            <Typography variant="body2" sx={{ fontWeight: 600, color: '#F8FAFC', mt: 0.25 }}>
              {a.categoria_nome}
            </Typography>
          </Box>
          <Box
            sx={{
              bgcolor: '#0F131C',
              borderRadius: '14px',
              border: '1px solid rgba(255, 255, 255, 0.06)',
              px: 2,
              py: 1.5,
            }}
          >
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
              Responsável
            </Typography>
            <Typography variant="body2" sx={{ fontWeight: 600, color: '#F8FAFC', mt: 0.25 }}>
              {a.realizado_por_nome}
            </Typography>
          </Box>
          <Box
            sx={{
              bgcolor: '#0F131C',
              borderRadius: '14px',
              border: '1px solid rgba(255, 255, 255, 0.06)',
              px: 2,
              py: 1.5,
            }}
          >
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
              Início
            </Typography>
            <Typography
              variant="body2"
              sx={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums', color: '#F8FAFC', mt: 0.25 }}
            >
              {formatarData(a.data_inicio)}
            </Typography>
          </Box>
        </Box>

        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: '2fr 1fr' },
            gap: 2,
            alignItems: 'stretch',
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
            <CardContent
              sx={{
                py: 1.75,
                '&:last-child': { pb: 1.75 },
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center',
                gap: 1,
                height: '100%',
              }}
            >
              <Box
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 1,
                }}
              >
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                  Progresso das atividades avaliadas
                </Typography>
                <Typography
                  variant="body2"
                  sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: '#F8FAFC' }}
                >
                  {formatarInteiro(atividadesAvaliadas)} / {formatarInteiro(totalAtividades)} (
                  {formatarPercentual(percentualAvaliadas)})
                </Typography>
              </Box>
              <LinearProgress
                variant="determinate"
                value={percentualAvaliadas}
                aria-label="Progresso das atividades avaliadas"
                sx={{
                  height: 8,
                  borderRadius: 999,
                  bgcolor: 'rgba(255, 255, 255, 0.08)',
                  '& .MuiLinearProgress-bar': {
                    borderRadius: 999,
                    bgcolor: percentualAvaliadas >= 100 ? '#10B981' : '#38BDF8',
                  },
                }}
              />
            </CardContent>
          </Card>

          <Card
            variant="outlined"
            sx={{
              bgcolor: corNota ? corNota.bg : '#0F131C',
              borderRadius: '14px',
              border: '1px solid',
              borderColor: corNota ? corNota.borda : 'rgba(255, 255, 255, 0.06)',
            }}
          >
            <CardContent
              sx={{
                py: 1.75,
                '&:last-child': { pb: 1.75 },
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: 1.5,
                height: '100%',
              }}
            >
              <Box>
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                  Nota Final
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                  Escala 0,0 a 5,0
                </Typography>
              </Box>
              {a.nota_final != null && corNota ? (
                <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 0.5 }}>
                  <Typography
                    variant="h4"
                    sx={{
                      fontWeight: 700,
                      fontVariantNumeric: 'tabular-nums',
                      color: corNota.corTexto,
                      lineHeight: 1,
                    }}
                  >
                    {formatarNota(a.nota_final)}
                  </Typography>
                  <Typography
                    variant="caption"
                    sx={{
                      fontWeight: 600,
                      fontVariantNumeric: 'tabular-nums',
                      color: 'text.secondary',
                    }}
                  >
                    / 5,0
                  </Typography>
                </Box>
              ) : (
                <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 600 }}>
                  Pendente
                </Typography>
              )}
            </CardContent>
          </Card>
        </Box>

        {(a.contexto_apresentacao || a.notas_revisao) && (
          <>
            <Divider sx={{ my: 2 }} />
            <Stack spacing={1}>
              {a.contexto_apresentacao && (
                <Typography variant="body2">
                  <strong>Contexto da apresentação:</strong> {a.contexto_apresentacao}
                </Typography>
              )}
              {a.notas_revisao && (
                <Typography variant="body2">
                  <strong>Notas da revisão:</strong> {a.notas_revisao}
                </Typography>
              )}
            </Stack>
          </>
        )}
      </Paper>

      {/* Navegação por Abas */}
      <Paper
        variant="outlined"
        sx={{
          mb: 3,
          overflow: 'hidden',
          bgcolor: '#141923',
          borderRadius: '20px',
          border: '1px solid rgba(255, 255, 255, 0.08)',
        }}
      >
        <Tabs
          value={abaAtiva}
          onChange={(_ev, novaAba: number) => setAbaAtiva(novaAba)}
          variant="scrollable"
          scrollButtons="auto"
          aria-label="Seções do relatório de auditoria"
          sx={{
            px: 1.5,
            bgcolor: '#0F131C',
            borderBottom: '1px solid rgba(255, 255, 255, 0.07)',
            '& .MuiTabs-indicator': {
              bgcolor: '#38BDF8',
            },
            '& .MuiTab-root.Mui-selected': {
              color: '#38BDF8',
            },
          }}
        >
          <Tab
            id="auditoria-tab-0"
            aria-controls="auditoria-tabpanel-0"
            icon={<DashboardOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label="Visão Geral"
            sx={{ fontWeight: 600 }}
          />
          <Tab
            id="auditoria-tab-1"
            aria-controls="auditoria-tabpanel-1"
            icon={<ChecklistOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label={`Atividades (${formatarInteiro(a.atividades.length)})`}
            sx={{ fontWeight: 600 }}
          />
          <Tab
            id="auditoria-tab-2"
            aria-controls="auditoria-tabpanel-2"
            icon={<AssignmentTurnedInOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label="Plano de Ação & Pendências"
            sx={{ fontWeight: 600 }}
          />
          <Tab
            id="auditoria-tab-3"
            aria-controls="auditoria-tabpanel-3"
            icon={<CompareArrowsOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label="Comparativo"
            sx={{ fontWeight: 600 }}
          />
          <Tab
            id="auditoria-tab-4"
            aria-controls="auditoria-tabpanel-4"
            icon={<AttachFileOutlinedIcon fontSize="small" />}
            iconPosition="start"
            label={`Anexos (${formatarInteiro(a.anexos.length)})`}
            sx={{ fontWeight: 600 }}
          />
        </Tabs>

        <Box sx={{ p: { xs: 2, sm: 2.5 } }}>
          {abaAtiva === 0 && (
            <Box role="tabpanel" id="auditoria-tabpanel-0" aria-labelledby="auditoria-tab-0">
              <Paper
                variant="outlined"
                sx={{
                  p: 2.25,
                  mb: 2.5,
                  bgcolor: '#0F131C',
                  borderRadius: '14px',
                  border: '1px solid rgba(255, 255, 255, 0.06)',
                  overflowX: 'auto',
                }}
              >
                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ display: 'block', mb: 1.5, fontWeight: 600 }}
                >
                  Fluxo de aprovação da auditoria
                </Typography>
                <Stepper
                  activeStep={etapaAtiva}
                  alternativeLabel
                  sx={{
                    minWidth: 420,
                    '& .MuiStepIcon-root': {
                      color: 'rgba(255, 255, 255, 0.14)',
                    },
                    '& .MuiStepIcon-root.Mui-active': {
                      color: '#38BDF8',
                    },
                    '& .MuiStepIcon-root.Mui-completed': {
                      color: '#10B981',
                    },
                    '& .MuiStepConnector-line': {
                      borderColor: 'rgba(255, 255, 255, 0.12)',
                    },
                  }}
                >
                  {ETAPAS_WORKFLOW.map((etapa) => (
                    <Step key={etapa.status}>
                      <StepLabel>{etapa.rotulo}</StepLabel>
                    </Step>
                  ))}
                </Stepper>
              </Paper>

              {token && usuario && (
                <WorkflowAuditoriaSection
                  token={token}
                  auditoria={a}
                  role={usuario.role}
                  usuarioId={usuario.id}
                />
              )}
              {token && usuario && (
                <CapaEquipeSection token={token} auditoria={a} role={usuario.role} />
              )}
            </Box>
          )}

          {abaAtiva === 1 && (
            <Box role="tabpanel" id="auditoria-tabpanel-1" aria-labelledby="auditoria-tab-1">
              {a.status === 'EM_ELABORACAO' && token && (
                <IncluirAtividadesCatalogoSection token={token} auditoriaId={a.id} />
              )}
              <AtividadesAuditoriaSection token={token!} auditoria={a} role={usuario?.role} />
              {a.status === 'EM_ELABORACAO' && token && (
                <NovaAtividadeForm token={token} auditoriaId={a.id} />
              )}
            </Box>
          )}

          {abaAtiva === 2 && (
            <Box role="tabpanel" id="auditoria-tabpanel-2" aria-labelledby="auditoria-tab-2">
              <PlanoAcaoSection token={token!} auditoria={a} />
              {token && <PendenciasRecuperacoesAuditoriaSection token={token} auditoria={a} />}
            </Box>
          )}

          {abaAtiva === 3 && (
            <Box role="tabpanel" id="auditoria-tabpanel-3" aria-labelledby="auditoria-tab-3">
              {token && <ComparativoVisitaSection token={token} auditoriaId={auditoriaId} />}
            </Box>
          )}

          {abaAtiva === 4 && (
            <Box role="tabpanel" id="auditoria-tabpanel-4" aria-labelledby="auditoria-tab-4">
              {token && <AnexosAuditoriaSection token={token} auditoria={a} />}
            </Box>
          )}
        </Box>
      </Paper>
    </>
  )
}
