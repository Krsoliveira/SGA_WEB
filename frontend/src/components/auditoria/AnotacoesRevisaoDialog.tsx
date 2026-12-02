import CheckCircleOutlined from '@mui/icons-material/CheckCircleOutlined'
import MarkEmailReadOutlined from '@mui/icons-material/MarkEmailReadOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import Paper from '@mui/material/Paper'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  criarAnotacaoRevisao,
  listarAnotacoesAtividade,
  marcarAnotacaoLida,
  responderAnotacaoRevisao,
  sanarAnotacaoRevisao,
} from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type {
  AnotacaoRevisaoOutput,
  Role,
  SituacaoAnotacaoRevisao,
  StatusAuditoria,
} from '../../types/api'
import { formatarData } from '../../utils/formatacao'

const MIN_CARACTERES_ANOTACAO = 5

const CONFIG_SITUACAO: Record<
  SituacaoAnotacaoRevisao,
  { label: string; color: 'warning' | 'info' | 'success' }
> = {
  ABERTA: { label: 'Aberta', color: 'warning' },
  RESPONDIDA: { label: 'Respondida', color: 'info' },
  SANADA: { label: 'Sanada', color: 'success' },
}

type Props = {
  open: boolean
  onClose: () => void
  token: string
  auditoriaId: number
  statusAuditoria: StatusAuditoria
  role?: Role
  atividade: { id: number; atividade_desc: string } | null
}

function extrairMensagemErro(err: unknown, fallback: string): string {
  if (err instanceof ApiError && err.message) {
    return err.message
  }
  return fallback
}

function ItemAnotacaoRevisao({
  anotacao,
  podeGerenciarRevisao,
  podeResponder,
  processando,
  onResponder,
  onSanar,
  onMarcarLida,
}: {
  anotacao: AnotacaoRevisaoOutput
  podeGerenciarRevisao: boolean
  podeResponder: boolean
  processando: boolean
  onResponder: (anotacaoId: number, obsAuditor: string) => Promise<void>
  onSanar: (anotacaoId: number) => void
  onMarcarLida: (anotacaoId: number) => void
}) {
  const [resposta, setResposta] = useState(anotacao.obs_auditor ?? '')
  const [erroResposta, setErroResposta] = useState<string | null>(null)
  const [enviandoResposta, setEnviandoResposta] = useState(false)

  const chipConfig = CONFIG_SITUACAO[anotacao.situacao]
  const naoSanada = anotacao.situacao !== 'SANADA'

  async function aoEnviarResposta() {
    const texto = resposta.trim()
    if (texto.length < MIN_CARACTERES_ANOTACAO) {
      setErroResposta(
        `Informe uma resposta com pelo menos ${MIN_CARACTERES_ANOTACAO} caracteres.`,
      )
      return
    }
    setErroResposta(null)
    setEnviandoResposta(true)
    try {
      await onResponder(anotacao.id, texto)
    } finally {
      setEnviandoResposta(false)
    }
  }

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Stack spacing={1.5}>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 1,
            flexWrap: 'wrap',
          }}
        >
          <Box>
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              {anotacao.revisor_nome}
            </Typography>
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ fontVariantNumeric: 'tabular-nums' }}
            >
              Registrada em {formatarData(anotacao.criado_em)}
            </Typography>
          </Box>
          <Chip label={chipConfig.label} color={chipConfig.color} size="small" variant="outlined" />
        </Box>

        <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
          {anotacao.obs_revisor}
        </Typography>

        {anotacao.obs_auditor && (
          <Box
            sx={{
              pl: 1.5,
              borderLeft: 3,
              borderColor: 'info.main',
            }}
          >
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
              Resposta de {anotacao.respondido_por_nome ?? 'Auditor'}
              {anotacao.respondido_em ? ` · ${formatarData(anotacao.respondido_em)}` : ''}
            </Typography>
            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap', mt: 0.25 }}>
              {anotacao.obs_auditor}
            </Typography>
          </Box>
        )}

        <Divider />

        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 1,
            flexWrap: 'wrap',
          }}
        >
          {anotacao.lido_em ? (
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ fontVariantNumeric: 'tabular-nums' }}
            >
              Lida por {anotacao.lido_por_nome ?? 'usuário'} em {formatarData(anotacao.lido_em)}
            </Typography>
          ) : (
            <Button
              size="small"
              variant="text"
              startIcon={<MarkEmailReadOutlined />}
              disabled={processando}
              onClick={() => onMarcarLida(anotacao.id)}
              sx={{ fontWeight: 600 }}
            >
              Marcar como lida
            </Button>
          )}

          {podeGerenciarRevisao && naoSanada && (
            <Button
              size="small"
              variant="outlined"
              color="success"
              startIcon={<CheckCircleOutlined />}
              disabled={processando}
              onClick={() => onSanar(anotacao.id)}
              sx={{ fontWeight: 600 }}
            >
              Marcar como sanada
            </Button>
          )}
        </Box>

        {podeResponder && naoSanada && (
          <Stack spacing={1} sx={{ pt: 0.5 }}>
            <TextField
              size="small"
              label="Responder anotação"
              multiline
              minRows={2}
              value={resposta}
              onChange={(e) => {
                setResposta(e.target.value)
                if (erroResposta) setErroResposta(null)
              }}
              error={Boolean(erroResposta)}
              helperText={erroResposta ?? undefined}
              disabled={processando || enviandoResposta}
              fullWidth
            />
            <Box>
              <Button
                size="small"
                variant="outlined"
                disabled={processando || enviandoResposta}
                onClick={() => void aoEnviarResposta()}
                sx={{ fontWeight: 600 }}
              >
                {enviandoResposta ? 'Enviando resposta…' : 'Enviar resposta'}
              </Button>
            </Box>
          </Stack>
        )}
      </Stack>
    </Paper>
  )
}

export function AnotacoesRevisaoDialog({
  open,
  onClose,
  token,
  auditoriaId,
  statusAuditoria,
  role,
  atividade,
}: Props) {
  const queryClient = useQueryClient()
  const [novaObsRevisor, setNovaObsRevisor] = useState('')
  const [erroNovaObs, setErroNovaObs] = useState<string | null>(null)
  const [erroAcao, setErroAcao] = useState<string | null>(null)

  const atividadeId = atividade?.id ?? null
  const podeGerenciarRevisao =
    (role === 'MANAGER' || role === 'ADMIN') && statusAuditoria !== 'CONCLUIDO'
  const podeResponder =
    statusAuditoria === 'EM_ELABORACAO' || statusAuditoria === 'PENDENTE_REVISAO'

  const consulta = useQuery({
    queryKey: ['anotacoes', auditoriaId, atividadeId],
    queryFn: () => listarAnotacoesAtividade(token, auditoriaId, atividadeId!),
    enabled: open && atividadeId != null,
  })

  function invalidarConsultas() {
    if (atividadeId != null) {
      void queryClient.invalidateQueries({ queryKey: ['anotacoes', auditoriaId, atividadeId] })
    }
    void queryClient.invalidateQueries({ queryKey: ['auditoria', auditoriaId] })
  }

  const mutacaoCriar = useMutation({
    mutationFn: (obsRevisor: string) =>
      criarAnotacaoRevisao(token, auditoriaId, atividadeId!, obsRevisor),
    onSuccess: () => {
      setNovaObsRevisor('')
      setErroNovaObs(null)
      setErroAcao(null)
      invalidarConsultas()
    },
    onError: (err) => {
      setErroAcao(extrairMensagemErro(err, 'Não foi possível criar a anotação de revisão.'))
    },
  })

  const mutacaoResponder = useMutation({
    mutationFn: ({ anotacaoId, obsAuditor }: { anotacaoId: number; obsAuditor: string }) =>
      responderAnotacaoRevisao(token, auditoriaId, atividadeId!, anotacaoId, obsAuditor),
    onSuccess: () => {
      setErroAcao(null)
      invalidarConsultas()
    },
    onError: (err) => {
      setErroAcao(extrairMensagemErro(err, 'Não foi possível registrar a resposta da anotação.'))
    },
  })

  const mutacaoSanar = useMutation({
    mutationFn: (anotacaoId: number) =>
      sanarAnotacaoRevisao(token, auditoriaId, atividadeId!, anotacaoId),
    onSuccess: () => {
      setErroAcao(null)
      invalidarConsultas()
    },
    onError: (err) => {
      setErroAcao(extrairMensagemErro(err, 'Não foi possível marcar a anotação como sanada.'))
    },
  })

  const mutacaoMarcarLida = useMutation({
    mutationFn: (anotacaoId: number) =>
      marcarAnotacaoLida(token, auditoriaId, atividadeId!, anotacaoId),
    onSuccess: () => {
      setErroAcao(null)
      invalidarConsultas()
    },
    onError: (err) => {
      setErroAcao(extrairMensagemErro(err, 'Não foi possível marcar a anotação como lida.'))
    },
  })

  const processando =
    mutacaoCriar.isPending ||
    mutacaoResponder.isPending ||
    mutacaoSanar.isPending ||
    mutacaoMarcarLida.isPending

  function aoCriarAnotacao() {
    const texto = novaObsRevisor.trim()
    if (texto.length < MIN_CARACTERES_ANOTACAO) {
      setErroNovaObs(
        `Informe a observação com pelo menos ${MIN_CARACTERES_ANOTACAO} caracteres.`,
      )
      return
    }
    setErroNovaObs(null)
    mutacaoCriar.mutate(texto)
  }

  const erroConsulta = consulta.error
    ? extrairMensagemErro(consulta.error, 'Não foi possível carregar as anotações de revisão.')
    : null
  const anotacoes = consulta.data?.items ?? []

  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullWidth
      maxWidth="md"
      aria-labelledby="titulo-anotacoes-revisao"
    >
      <DialogTitle id="titulo-anotacoes-revisao" sx={{ fontWeight: 600 }}>
        Revisão item a item
        {atividade ? ` — ${atividade.atividade_desc}` : ''}
      </DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          {erroAcao && (
            <Alert severity="error" onClose={() => setErroAcao(null)}>
              {erroAcao}
            </Alert>
          )}

          {podeGerenciarRevisao && (
            <Paper variant="outlined" sx={{ p: 2 }}>
              <Stack spacing={1.5}>
                <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                  Nova anotação de revisão
                </Typography>
                <TextField
                  size="small"
                  label="Observação do revisor"
                  multiline
                  minRows={2}
                  value={novaObsRevisor}
                  onChange={(e) => {
                    setNovaObsRevisor(e.target.value)
                    if (erroNovaObs) setErroNovaObs(null)
                  }}
                  error={Boolean(erroNovaObs)}
                  helperText={
                    erroNovaObs ?? `Mínimo de ${MIN_CARACTERES_ANOTACAO} caracteres.`
                  }
                  disabled={processando}
                  fullWidth
                />
                <Box>
                  <Button
                    variant="contained"
                    size="small"
                    disabled={processando}
                    onClick={aoCriarAnotacao}
                    sx={{ fontWeight: 600 }}
                  >
                    {mutacaoCriar.isPending ? 'Salvando…' : 'Registrar anotação'}
                  </Button>
                </Box>
              </Stack>
            </Paper>
          )}

          {consulta.isLoading ? (
            <Stack spacing={1.5}>
              <Skeleton variant="rounded" height={110} />
              <Skeleton variant="rounded" height={110} />
            </Stack>
          ) : erroConsulta ? (
            <Alert
              severity="error"
              action={
                <Button color="inherit" size="small" onClick={() => void consulta.refetch()}>
                  Tentar novamente
                </Button>
              }
            >
              {erroConsulta}
            </Alert>
          ) : anotacoes.length === 0 ? (
            <Alert severity="info">
              Nenhuma anotação de revisão registrada para esta atividade.
            </Alert>
          ) : (
            <Stack spacing={1.5}>
              {anotacoes.map((anotacao) => (
                <ItemAnotacaoRevisao
                  key={`${anotacao.id}-${anotacao.atualizado_em}`}
                  anotacao={anotacao}
                  podeGerenciarRevisao={podeGerenciarRevisao}
                  podeResponder={podeResponder}
                  processando={processando}
                  onResponder={async (anotacaoId, obsAuditor) => {
                    await mutacaoResponder.mutateAsync({ anotacaoId, obsAuditor })
                  }}
                  onSanar={(anotacaoId) => mutacaoSanar.mutate(anotacaoId)}
                  onMarcarLida={(anotacaoId) => mutacaoMarcarLida.mutate(anotacaoId)}
                />
              ))}
            </Stack>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} sx={{ fontWeight: 600 }}>
          Fechar
        </Button>
      </DialogActions>
    </Dialog>
  )
}
