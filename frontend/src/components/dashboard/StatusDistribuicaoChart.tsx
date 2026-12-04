import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Typography from '@mui/material/Typography'
import { alpha } from '@mui/material/styles'
import type { StatusAuditoria } from '../../types/api'
import { formatarInteiro, formatarPercentual } from '../../utils/formatacao'

export interface ResumoDistribuicaoStatus {
  total: number
  em_elaboracao: number
  pendente_revisao: number
  aprovado: number
  concluido: number
}

interface StatusDistribuicaoChartProps {
  resumo: ResumoDistribuicaoStatus
  statusAtivo: string
  onSelecionarStatus: (status: string) => void
}

interface EtapaConfig {
  status: StatusAuditoria
  rotulo: string
  chave: keyof Omit<ResumoDistribuicaoStatus, 'total'>
  cor: string
  corTexto: string
}

const ETAPAS: EtapaConfig[] = [
  {
    status: 'EM_ELABORACAO',
    rotulo: 'Em elaboração',
    chave: 'em_elaboracao',
    cor: '#38BDF8',
    corTexto: '#7DD3FC',
  },
  {
    status: 'PENDENTE_REVISAO',
    rotulo: 'Pendente de revisão',
    chave: 'pendente_revisao',
    cor: '#F59E0B',
    corTexto: '#FCD34D',
  },
  {
    status: 'APROVADO',
    rotulo: 'Aprovados',
    chave: 'aprovado',
    cor: '#10B981',
    corTexto: '#6EE7B7',
  },
  {
    status: 'CONCLUIDO',
    rotulo: 'Concluídos',
    chave: 'concluido',
    cor: '#94A3B8',
    corTexto: '#CBD5E1',
  },
]

const WAVE_W = 260
const WAVE_H = 88
const BASE_Y = 76
const MAX_BAR_H = 54

const GAUGE_CX = 110
const GAUGE_CY = 104
const GAUGE_R = 76
const GAUGE_ARC_LEN = Math.PI * GAUGE_R

function montarCaminhoCurvaSuave(pontos: { x: number; y: number }[]): string {
  if (pontos.length === 0) return ''
  if (pontos.length === 1) return `M ${pontos[0].x} ${pontos[0].y}`
  let d = `M ${pontos[0].x.toFixed(1)} ${pontos[0].y.toFixed(1)}`
  for (let i = 0; i < pontos.length - 1; i += 1) {
    const p0 = pontos[i]
    const p1 = pontos[i + 1]
    const cx = (p0.x + p1.x) / 2
    d += ` C ${cx.toFixed(1)} ${p0.y.toFixed(1)}, ${cx.toFixed(1)} ${p1.y.toFixed(1)}, ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`
  }
  return d
}

export function StatusDistribuicaoChart({
  resumo,
  statusAtivo,
  onSelecionarStatus,
}: StatusDistribuicaoChartProps) {
  const somaEtapas =
    resumo.em_elaboracao + resumo.pendente_revisao + resumo.aprovado + resumo.concluido
  const basePercentual = resumo.total > 0 ? resumo.total : somaEtapas

  const segmentos = ETAPAS.map((etapa, idx) => {
    const valor = resumo[etapa.chave]
    const fracao = basePercentual > 0 ? valor / basePercentual : 0
    const percentual = fracao * 100
    const alturaBarra = basePercentual > 0 ? Math.max(8, fracao * MAX_BAR_H) : 6
    const xCentro = 34 + idx * 64
    const yTopo = BASE_Y - alturaBarra
    return {
      ...etapa,
      valor,
      percentual,
      alturaBarra,
      xCentro,
      yTopo,
    }
  })

  const pontosCurva = [
    { x: 10, y: BASE_Y - 6 },
    ...segmentos.map((s) => ({ x: s.xCentro, y: s.yTopo })),
    { x: WAVE_W - 10, y: BASE_Y - 6 },
  ]
  const curvaLinha = montarCaminhoCurvaSuave(pontosCurva)
  const curvaArea = `${curvaLinha} L ${WAVE_W - 10} ${BASE_Y} L 10 ${BASE_Y} Z`

  const concluidasEAprovadas = resumo.aprovado + resumo.concluido
  const indiceConclusao =
    basePercentual > 0 ? Math.min(100, (concluidasEAprovadas / basePercentual) * 100) : 0
  const gaugeProgresso = (indiceConclusao / 100) * GAUGE_ARC_LEN
  const anguloPontaRad = Math.PI * (1 - indiceConclusao / 100)
  const pontaX = GAUGE_CX + GAUGE_R * Math.cos(anguloPontaRad)
  const pontaY = GAUGE_CY - GAUGE_R * Math.sin(anguloPontaRad)

  const tiquesGauge = [0, 0.25, 0.5, 0.75, 1].map((t) => {
    const ang = Math.PI * (1 - t)
    return {
      x1: GAUGE_CX + (GAUGE_R + 10) * Math.cos(ang),
      y1: GAUGE_CY - (GAUGE_R + 10) * Math.sin(ang),
      x2: GAUGE_CX + (GAUGE_R + 15) * Math.cos(ang),
      y2: GAUGE_CY - (GAUGE_R + 15) * Math.sin(ang),
    }
  })

  const temFiltroStatus = statusAtivo !== 'TODOS' && statusAtivo !== ''

  function alternarStatus(status: StatusAuditoria) {
    if (statusAtivo === status) {
      onSelecionarStatus('TODOS')
    } else {
      onSelecionarStatus(status)
    }
  }

  return (
    <>
      {/* Card 1 — Distribuição por Etapa (estilo Wind Status) */}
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
            'radial-gradient(circle at 85% 15%, rgba(56, 189, 248, 0.10), transparent 60%)',
        }}
      >
        <CardContent
          sx={{
            flex: 1,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            gap: 1.75,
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
                Distribuição por etapa da auditoria
              </Typography>
              <Typography variant="caption" sx={{ color: 'text.secondary', display: 'block' }}>
                Clique para filtrar a tabela
              </Typography>
            </Box>
            {temFiltroStatus && (
              <Button
                size="small"
                onClick={() => onSelecionarStatus('TODOS')}
                sx={{
                  fontWeight: 600,
                  fontSize: '0.72rem',
                  minWidth: 'auto',
                  px: 1,
                  py: 0.25,
                  color: '#7DD3FC',
                }}
              >
                Mostrar todas
              </Button>
            )}
          </Box>

          {/* Gráfico SVG Onda + Barras finas luminosas */}
          <Box sx={{ width: '100%', display: 'flex', justifyContent: 'center' }}>
            <svg
              width="100%"
              height={WAVE_H}
              viewBox={`0 0 ${WAVE_W} ${WAVE_H}`}
              preserveAspectRatio="xMidYMid meet"
              role="img"
              aria-label={`Distribuição de ${formatarInteiro(resumo.total)} auditorias por etapa`}
            >
              <defs>
                <linearGradient id="sga-wave-fill" x1="0%" y1="0%" x2="0%" y2="100%">
                  <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.28" />
                  <stop offset="100%" stopColor="#1E40AF" stopOpacity="0.01" />
                </linearGradient>
                <linearGradient id="sga-wave-stroke" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#38BDF8" />
                  <stop offset="50%" stopColor="#60A5FA" />
                  <stop offset="100%" stopColor="#10B981" />
                </linearGradient>
              </defs>

              {[24, 48, BASE_Y].map((y) => (
                <line
                  key={y}
                  x1={10}
                  y1={y}
                  x2={WAVE_W - 10}
                  y2={y}
                  stroke="rgba(255,255,255,0.06)"
                  strokeWidth={1}
                  strokeDasharray={y === BASE_Y ? undefined : '3 4'}
                />
              ))}

              <path d={curvaArea} fill="url(#sga-wave-fill)" />
              <path
                d={curvaLinha}
                fill="none"
                stroke="url(#sga-wave-stroke)"
                strokeWidth={2}
                strokeLinecap="round"
              />

              {segmentos.map((seg) => {
                const ativo = statusAtivo === seg.status
                const opacidade = temFiltroStatus && !ativo ? 0.3 : 1
                const barW = 7
                const auxH1 = Math.max(4, seg.alturaBarra * 0.58)
                const auxH2 = Math.max(4, seg.alturaBarra * 0.42)
                return (
                  <g
                    key={seg.status}
                    style={{ cursor: 'pointer', opacity: opacidade, transition: 'opacity 160ms ease' }}
                    onClick={() => alternarStatus(seg.status)}
                  >
                    <title>{`${seg.rotulo}: ${formatarInteiro(seg.valor)} (${formatarPercentual(seg.percentual)})`}</title>
                    <rect
                      x={seg.xCentro - 12}
                      y={BASE_Y - auxH1}
                      width={4}
                      height={auxH1}
                      rx={2}
                      fill={seg.cor}
                      opacity={0.35}
                    />
                    <rect
                      x={seg.xCentro - barW / 2}
                      y={seg.yTopo}
                      width={barW}
                      height={seg.alturaBarra}
                      rx={3.5}
                      fill={seg.cor}
                    />
                    <rect
                      x={seg.xCentro + 8}
                      y={BASE_Y - auxH2}
                      width={4}
                      height={auxH2}
                      rx={2}
                      fill={seg.cor}
                      opacity={0.35}
                    />
                    <circle
                      cx={seg.xCentro}
                      cy={seg.yTopo}
                      r={ativo ? 4.5 : 3}
                      fill="#0F131C"
                      stroke={seg.cor}
                      strokeWidth={2}
                    />
                  </g>
                )
              })}
            </svg>
          </Box>

          {/* Legenda interativa em botões clicáveis */}
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: 'repeat(2, minmax(0, 1fr))',
              gap: 0.75,
            }}
          >
            {segmentos.map((seg) => {
              const ativo = statusAtivo === seg.status
              return (
                <Box
                  key={seg.status}
                  component="button"
                  type="button"
                  aria-pressed={ativo}
                  onClick={() => alternarStatus(seg.status)}
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 0.75,
                    px: 1,
                    py: 0.65,
                    borderRadius: '10px',
                    border: '1px solid',
                    borderColor: ativo ? seg.cor : 'rgba(255, 255, 255, 0.07)',
                    bgcolor: ativo ? alpha(seg.cor, 0.16) : 'rgba(255, 255, 255, 0.02)',
                    cursor: 'pointer',
                    textAlign: 'left',
                    fontFamily: 'inherit',
                    transition: 'background-color 150ms ease, border-color 150ms ease',
                    '&:hover': {
                      bgcolor: alpha(seg.cor, 0.12),
                      borderColor: alpha(seg.cor, 0.65),
                    },
                    '&:focus-visible': {
                      outline: '2px solid #38BDF8',
                      outlineOffset: 2,
                    },
                  }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75, minWidth: 0 }}>
                    <Box
                      component="span"
                      aria-hidden
                      sx={{
                        width: 8,
                        height: 8,
                        borderRadius: '50%',
                        bgcolor: seg.cor,
                        boxShadow: `0 0 8px ${alpha(seg.cor, 0.7)}`,
                        flexShrink: 0,
                      }}
                    />
                    <Typography
                      variant="caption"
                      noWrap
                      sx={{
                        fontWeight: 600,
                        color: ativo ? seg.corTexto : '#E2E8F0',
                      }}
                    >
                      {seg.rotulo}
                    </Typography>
                  </Box>
                  <Typography
                    variant="caption"
                    sx={{
                      fontWeight: 700,
                      fontVariantNumeric: 'tabular-nums',
                      color: ativo ? seg.corTexto : '#F8FAFC',
                      flexShrink: 0,
                    }}
                  >
                    {formatarInteiro(seg.valor)}
                  </Typography>
                </Box>
              )
            })}
          </Box>
        </CardContent>
      </Card>

      {/* Card 2 — Índice de Conclusão (estilo UV Index Gauge Semicircular) */}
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
            'radial-gradient(circle at 50% 95%, rgba(56, 189, 248, 0.12), transparent 65%)',
        }}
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
          <Box>
            <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#F8FAFC' }}>
              Índice de Conclusão
            </Typography>
            <Typography variant="caption" sx={{ color: 'text.secondary', display: 'block' }}>
              Aprovadas e concluídas no ciclo
            </Typography>
          </Box>

          <Box
            sx={{
              position: 'relative',
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              my: 0.25,
            }}
          >
            <svg
              width={220}
              height={120}
              viewBox="0 0 220 120"
              role="img"
              aria-label={`Índice de conclusão de ${formatarPercentual(indiceConclusao)}`}
            >
              <defs>
                <linearGradient id="sga-gauge-grad" x1="0%" y1="100%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#2563EB" />
                  <stop offset="60%" stopColor="#38BDF8" />
                  <stop offset="100%" stopColor="#7DD3FC" />
                </linearGradient>
              </defs>

              {tiquesGauge.map((t, idx) => (
                <line
                  key={idx}
                  x1={t.x1}
                  y1={t.y1}
                  x2={t.x2}
                  y2={t.y2}
                  stroke="rgba(255,255,255,0.18)"
                  strokeWidth={1.5}
                  strokeLinecap="round"
                />
              ))}

              {/* Trilha semicircular escura */}
              <path
                d={`M ${GAUGE_CX - GAUGE_R} ${GAUGE_CY} A ${GAUGE_R} ${GAUGE_R} 0 0 1 ${GAUGE_CX + GAUGE_R} ${GAUGE_CY}`}
                fill="none"
                stroke="rgba(255,255,255,0.08)"
                strokeWidth={13}
                strokeLinecap="round"
              />

              {/* Arco luminoso de progresso */}
              {indiceConclusao > 0 && (
                <path
                  d={`M ${GAUGE_CX - GAUGE_R} ${GAUGE_CY} A ${GAUGE_R} ${GAUGE_R} 0 0 1 ${GAUGE_CX + GAUGE_R} ${GAUGE_CY}`}
                  fill="none"
                  stroke="url(#sga-gauge-grad)"
                  strokeWidth={13}
                  strokeLinecap="round"
                  strokeDasharray={`${gaugeProgresso} ${GAUGE_ARC_LEN}`}
                />
              )}

              {indiceConclusao > 0 && (
                <circle
                  cx={pontaX}
                  cy={pontaY}
                  r={5.5}
                  fill="#F8FAFC"
                  stroke="#38BDF8"
                  strokeWidth={2.5}
                />
              )}
            </svg>

            <Box
              sx={{
                position: 'absolute',
                bottom: 8,
                left: 0,
                right: 0,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                pointerEvents: 'none',
              }}
            >
              <Typography
                variant="h5"
                sx={{
                  fontWeight: 700,
                  fontSize: '1.75rem',
                  lineHeight: 1.05,
                  fontVariantNumeric: 'tabular-nums',
                  color: '#F8FAFC',
                }}
              >
                {formatarPercentual(indiceConclusao)}
              </Typography>
              <Typography
                variant="caption"
                sx={{
                  color: '#94A3B8',
                  fontWeight: 600,
                  fontVariantNumeric: 'tabular-nums',
                }}
              >
                {formatarInteiro(concluidasEAprovadas)} de {formatarInteiro(resumo.total)}
              </Typography>
            </Box>
          </Box>

          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 1,
              pt: 1,
              borderTop: '1px solid rgba(255, 255, 255, 0.06)',
            }}
          >
            <Typography
              variant="caption"
              sx={{ color: '#6EE7B7', fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}
            >
              Aprovados: {formatarInteiro(resumo.aprovado)}
            </Typography>
            <Typography
              variant="caption"
              sx={{ color: '#CBD5E1', fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}
            >
              Concluídos: {formatarInteiro(resumo.concluido)}
            </Typography>
          </Box>
        </CardContent>
      </Card>
    </>
  )
}
