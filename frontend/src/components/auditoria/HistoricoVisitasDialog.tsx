import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Paper from '@mui/material/Paper'
import Skeleton from '@mui/material/Skeleton'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { obterHistoricoVisitasAtividade } from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type { VisitaAnteriorAtividadeOutput } from '../../types/api'
import { formatarData } from '../../utils/formatacao'
import { rotuloSituacao } from '../../utils/situacaoAtividade'

type Props = {
  open: boolean
  onClose: () => void
  token: string
  auditoriaId: number
  atividade: { id: number; atividade_desc: string } | null
}

function CardVisitaAnterior({
  titulo,
  visita,
}: {
  titulo: string
  visita: VisitaAnteriorAtividadeOutput | null
}) {
  if (!visita) {
    return (
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 0.5 }}>
          {titulo}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Sem registro anterior disponível.
        </Typography>
      </Paper>
    )
  }

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 1,
          flexWrap: 'wrap',
          mb: 1.5,
        }}
      >
        <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
          {titulo} — Relatório{' '}
          <Box component="span" sx={{ fontVariantNumeric: 'tabular-nums' }}>
            {visita.codigo_relatorio}
          </Box>
        </Typography>
        <Chip label={rotuloSituacao(visita.situacao)} size="small" variant="outlined" />
      </Box>

      <Typography
        variant="body2"
        color="text.secondary"
        sx={{ mb: 1, fontVariantNumeric: 'tabular-nums' }}
      >
        Data da visita: {formatarData(visita.data_inicio)}
        {visita.data_final ? ` a ${formatarData(visita.data_final)}` : ''}
        {visita.horas_gastas != null && visita.horas_gastas !== ''
          ? ` · Horas gastas: ${visita.horas_gastas}h`
          : ''}
      </Typography>

      {visita.nao_realizada_nesta_visita && (
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          Atividade marcada como não realizada nessa visita.
        </Typography>
      )}

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
        {visita.periodo_abrangido && (
          <Typography variant="body2">
            <strong>Período abrangido:</strong> {visita.periodo_abrangido}
          </Typography>
        )}
        {(visita.periodo_inicio || visita.periodo_fim) && (
          <Typography variant="body2" sx={{ fontVariantNumeric: 'tabular-nums' }}>
            <strong>Período examinado:</strong>{' '}
            {visita.periodo_inicio ? formatarData(visita.periodo_inicio) : '—'} até{' '}
            {visita.periodo_fim ? formatarData(visita.periodo_fim) : '—'}
          </Typography>
        )}
        {visita.testes_realizados && (
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
            <strong>Testes realizados:</strong> {visita.testes_realizados}
          </Typography>
        )}
        {visita.extensao_exames && (
          <Typography variant="body2">
            <strong>Extensão dos exames:</strong> {visita.extensao_exames}
          </Typography>
        )}
        {visita.criterio_amostragem && (
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
            <strong>Critério de amostragem:</strong> {visita.criterio_amostragem}
          </Typography>
        )}
        {visita.observacao_resumo && (
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
            <strong>Observação / Resumo:</strong> {visita.observacao_resumo}
          </Typography>
        )}
        {visita.nao_conformidade && (
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
            <strong>Não conformidade:</strong> {visita.nao_conformidade}
          </Typography>
        )}
        {visita.recomendacao && (
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
            <strong>Recomendação:</strong> {visita.recomendacao}
          </Typography>
        )}
      </Box>
    </Paper>
  )
}

export function HistoricoVisitasDialog({ open, onClose, token, auditoriaId, atividade }: Props) {
  const historico = useQuery({
    queryKey: ['historico-visitas-atividade', auditoriaId, atividade?.id],
    queryFn: () => obterHistoricoVisitasAtividade(token, auditoriaId, atividade!.id),
    enabled: open && Boolean(atividade),
  })

  const dados = historico.data
  const ultimaVisita = dados ? (dados.ultima_visita ?? dados.visitas?.[0] ?? null) : null
  const penultimaVisita = dados ? (dados.penultima_visita ?? dados.visitas?.[1] ?? null) : null
  const semVisitas = !ultimaVisita && !penultimaVisita

  const erroMsg =
    historico.error instanceof ApiError
      ? historico.error.message
      : historico.error
        ? 'Não foi possível carregar o histórico de visitas desta atividade.'
        : null

  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullWidth
      maxWidth="md"
      aria-labelledby="titulo-historico-visitas"
    >
      <DialogTitle id="titulo-historico-visitas">
        Última e Penúltima Visitas
        {atividade ? ` — ${atividade.atividade_desc}` : ''}
      </DialogTitle>
      <DialogContent dividers>
        {historico.isLoading ? (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <Skeleton variant="rounded" height={110} />
            <Skeleton variant="rounded" height={110} />
          </Box>
        ) : erroMsg ? (
          <Alert
            severity="error"
            action={
              <Button color="inherit" size="small" onClick={() => historico.refetch()}>
                Tentar novamente
              </Button>
            }
          >
            {erroMsg}
          </Alert>
        ) : semVisitas ? (
          <Alert severity="info">
            Não há visitas anteriores registradas para esta atividade nesta unidade.
          </Alert>
        ) : (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <CardVisitaAnterior titulo="Última visita" visita={ultimaVisita} />
            <CardVisitaAnterior titulo="Penúltima visita" visita={penultimaVisita} />
          </Box>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Fechar</Button>
      </DialogActions>
    </Dialog>
  )
}
