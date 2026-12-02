import AccountBalanceWalletOutlinedIcon from '@mui/icons-material/AccountBalanceWalletOutlined'
import AddOutlinedIcon from '@mui/icons-material/AddOutlined'
import DeleteOutlinedIcon from '@mui/icons-material/DeleteOutlined'
import PendingActionsOutlinedIcon from '@mui/icons-material/PendingActionsOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Checkbox from '@mui/material/Checkbox'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import FormControlLabel from '@mui/material/FormControlLabel'
import IconButton from '@mui/material/IconButton'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { ApiError } from '../../api/client'
import {
  criarPendenciaAuditoria,
  criarRecuperacaoAuditoria,
  listarPendencias,
  listarRecuperacoes,
  removerRecuperacao,
} from '../../api/gestaoSiai'
import type { AuditoriaDetalhe, RecuperacaoOutput, SituacaoPendencia } from '../../types/api'
import { formatarData, formatarMoedaBrl } from '../../utils/formatacao'

const MIN_DESCRICAO = 5

const META_SITUACAO: Record<
  SituacaoPendencia,
  { rotulo: string; cor: 'warning' | 'info' | 'success' | 'error' }
> = {
  ABERTA: { rotulo: 'Aberta', cor: 'warning' },
  EM_ANDAMENTO: { rotulo: 'Em andamento', cor: 'info' },
  SOLUCIONADA: { rotulo: 'Solucionada', cor: 'success' },
  REINCIDENTE: { rotulo: 'Reincidente', cor: 'error' },
}

interface Props {
  token: string
  auditoria: AuditoriaDetalhe
}

function extrairMensagemErro(err: unknown, padrao: string): string {
  if (err instanceof ApiError && err.message) {
    return err.message
  }
  return padrao
}

function hojeIsoUtc(): string {
  return new Date().toISOString().slice(0, 10)
}

export function PendenciasRecuperacoesAuditoriaSection({ token, auditoria }: Props) {
  const queryClient = useQueryClient()

  // Formulário de nova pendência
  const [formPendAberto, setFormPendAberto] = useState(false)
  const [pendDescricao, setPendDescricao] = useState('')
  const [pendAtividadeId, setPendAtividadeId] = useState<number | ''>('')
  const [pendReincidente, setPendReincidente] = useState(false)
  const [erroPendCampo, setErroPendCampo] = useState<string | null>(null)

  // Formulário de nova recuperação financeira
  const [formRecAberto, setFormRecAberto] = useState(false)
  const [recValor, setRecValor] = useState('')
  const [recData, setRecData] = useState(hojeIsoUtc())
  const [recDescricao, setRecDescricao] = useState('')
  const [recAtividadeId, setRecAtividadeId] = useState<number | ''>('')
  const [erroRecValor, setErroRecValor] = useState<string | null>(null)
  const [erroRecData, setErroRecData] = useState<string | null>(null)
  const [erroRecDesc, setErroRecDesc] = useState<string | null>(null)

  // Feedback e remoção
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const [sucesso, setSucesso] = useState<string | null>(null)
  const [recParaRemover, setRecParaRemover] = useState<RecuperacaoOutput | null>(null)

  const consultaPendencias = useQuery({
    queryKey: ['auditoria-pendencias', auditoria.id],
    queryFn: () =>
      listarPendencias(token, { auditoria_origem_id: auditoria.id, page: 1, size: 50 }),
  })

  const consultaRecuperacoes = useQuery({
    queryKey: ['auditoria-recuperacoes', auditoria.id],
    queryFn: () => listarRecuperacoes(token, { auditoria_id: auditoria.id, page: 1, size: 50 }),
  })

  function invalidarQueries() {
    void queryClient.invalidateQueries({ queryKey: ['auditoria-pendencias', auditoria.id] })
    void queryClient.invalidateQueries({ queryKey: ['auditoria-recuperacoes', auditoria.id] })
    void queryClient.invalidateQueries({ queryKey: ['pendencias'] })
    void queryClient.invalidateQueries({ queryKey: ['recuperacoes'] })
    void queryClient.invalidateQueries({ queryKey: ['resumo'] })
  }

  const mutacaoCriarPendencia = useMutation({
    mutationFn: () =>
      criarPendenciaAuditoria(token, auditoria.id, {
        descricao: pendDescricao.trim(),
        atividade_origem_id: pendAtividadeId === '' ? null : pendAtividadeId,
        reincidente: pendReincidente,
      }),
    onSuccess: () => {
      setPendDescricao('')
      setPendAtividadeId('')
      setPendReincidente(false)
      setErroPendCampo(null)
      setErroGeral(null)
      setFormPendAberto(false)
      setSucesso('Pendência registrada com sucesso.')
      invalidarQueries()
    },
    onError: (err) => {
      setSucesso(null)
      setErroGeral(extrairMensagemErro(err, 'Não foi possível registrar a pendência.'))
    },
  })

  const mutacaoCriarRecuperacao = useMutation({
    mutationFn: (valorNumerico: number) =>
      criarRecuperacaoAuditoria(token, auditoria.id, {
        valor: valorNumerico,
        data_recuperacao: recData,
        descricao: recDescricao.trim(),
        atividade_id: recAtividadeId === '' ? null : recAtividadeId,
      }),
    onSuccess: () => {
      setRecValor('')
      setRecData(hojeIsoUtc())
      setRecDescricao('')
      setRecAtividadeId('')
      setErroRecValor(null)
      setErroRecData(null)
      setErroRecDesc(null)
      setErroGeral(null)
      setFormRecAberto(false)
      setSucesso('Recuperação financeira registrada com sucesso.')
      invalidarQueries()
    },
    onError: (err) => {
      setSucesso(null)
      setErroGeral(extrairMensagemErro(err, 'Não foi possível registrar a recuperação financeira.'))
    },
  })

  const mutacaoRemoverRec = useMutation({
    mutationFn: (recuperacaoId: number) => removerRecuperacao(token, recuperacaoId),
    onSuccess: () => {
      setRecParaRemover(null)
      setErroGeral(null)
      setSucesso('Recuperação financeira removida.')
      invalidarQueries()
    },
    onError: (err) => {
      setSucesso(null)
      setErroGeral(extrairMensagemErro(err, 'Não foi possível remover a recuperação financeira.'))
    },
  })

  function aoSubmeterPendencia() {
    if (pendDescricao.trim().length < MIN_DESCRICAO) {
      setErroPendCampo(`Informe uma descrição com pelo menos ${MIN_DESCRICAO} caracteres.`)
      return
    }
    setErroPendCampo(null)
    setErroGeral(null)
    mutacaoCriarPendencia.mutate()
  }

  function aoSubmeterRecuperacao() {
    const valorNormalizado = recValor.trim().replace(',', '.')
    const valorNum = Number(valorNormalizado)
    let valido = true

    if (!valorNormalizado || !Number.isFinite(valorNum) || valorNum <= 0) {
      setErroRecValor('Informe um valor estritamente maior que zero.')
      valido = false
    } else {
      setErroRecValor(null)
    }

    if (!recData) {
      setErroRecData('Informe a data da recuperação.')
      valido = false
    } else {
      setErroRecData(null)
    }

    if (recDescricao.trim().length < MIN_DESCRICAO) {
      setErroRecDesc(`Informe uma descrição com pelo menos ${MIN_DESCRICAO} caracteres.`)
      valido = false
    } else {
      setErroRecDesc(null)
    }

    if (!valido) return
    setErroGeral(null)
    mutacaoCriarRecuperacao.mutate(valorNum)
  }

  const pendencias = consultaPendencias.data?.items ?? []
  const recuperacoes = consultaRecuperacoes.data?.items ?? []
  const totalRecuperadoAuditoria = recuperacoes.reduce((acc, r) => {
    const n = typeof r.valor === 'string' ? Number(r.valor) : r.valor
    return acc + (Number.isFinite(n) ? n : 0)
  }, 0)

  return (
    <Paper variant="outlined" sx={{ p: 2.5, mb: 3 }}>
      <Box
        sx={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 1.5,
          mb: 2,
        }}
      >
        <Box>
          <Typography variant="h6" component="h2" sx={{ fontWeight: 600 }}>
            Pendências da Unidade e Recuperação Financeira
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {pendencias.length} pendência(s) · {recuperacoes.length} recuperação(ões) (
            {formatarMoedaBrl(totalRecuperadoAuditoria)})
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
          <Button
            variant="outlined"
            size="small"
            startIcon={<AddOutlinedIcon />}
            onClick={() => setFormPendAberto((v) => !v)}
            sx={{ fontWeight: 600 }}
          >
            Nova pendência
          </Button>
          <Button
            variant="outlined"
            size="small"
            color="success"
            startIcon={<AddOutlinedIcon />}
            onClick={() => setFormRecAberto((v) => !v)}
            sx={{ fontWeight: 600 }}
          >
            Nova recuperação
          </Button>
        </Box>
      </Box>

      {erroGeral && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErroGeral(null)}>
          {erroGeral}
        </Alert>
      )}
      {sucesso && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSucesso(null)}>
          {sucesso}
        </Alert>
      )}

      {formPendAberto && (
        <Paper variant="outlined" sx={{ p: 2, mb: 2, bgcolor: 'background.default' }}>
          <Stack spacing={1.5}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Registrar pendência da unidade
            </Typography>
            <TextField
              label="Descrição da pendência"
              size="small"
              multiline
              minRows={2}
              value={pendDescricao}
              onChange={(e) => {
                setPendDescricao(e.target.value)
                if (erroPendCampo) setErroPendCampo(null)
              }}
              error={Boolean(erroPendCampo)}
              helperText={erroPendCampo ?? `Mínimo de ${MIN_DESCRICAO} caracteres.`}
              disabled={mutacaoCriarPendencia.isPending}
              fullWidth
            />
            {auditoria.atividades.length > 0 && (
              <TextField
                select
                label="Atividade de origem (opcional)"
                size="small"
                value={pendAtividadeId}
                onChange={(e) =>
                  setPendAtividadeId(e.target.value === '' ? '' : Number(e.target.value))
                }
                disabled={mutacaoCriarPendencia.isPending}
                fullWidth
              >
                <MenuItem value="">Nenhuma</MenuItem>
                {auditoria.atividades.map((at) => (
                  <MenuItem key={at.id} value={at.id}>
                    {at.atividade_desc}
                  </MenuItem>
                ))}
              </TextField>
            )}
            <FormControlLabel
              control={
                <Checkbox
                  checked={pendReincidente}
                  onChange={(e) => setPendReincidente(e.target.checked)}
                  disabled={mutacaoCriarPendencia.isPending}
                />
              }
              label="Pendência reincidente"
            />
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Button
                variant="contained"
                size="small"
                disabled={mutacaoCriarPendencia.isPending}
                onClick={aoSubmeterPendencia}
                sx={{ fontWeight: 600 }}
              >
                {mutacaoCriarPendencia.isPending ? 'Salvando…' : 'Registrar pendência'}
              </Button>
              <Button
                size="small"
                disabled={mutacaoCriarPendencia.isPending}
                onClick={() => setFormPendAberto(false)}
                sx={{ fontWeight: 600 }}
              >
                Cancelar
              </Button>
            </Box>
          </Stack>
        </Paper>
      )}

      {formRecAberto && (
        <Paper variant="outlined" sx={{ p: 2, mb: 2, bgcolor: 'background.default' }}>
          <Stack spacing={1.5}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Registrar recuperação financeira
            </Typography>
            <Box
              sx={{
                display: 'grid',
                gap: 1.5,
                gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
              }}
            >
              <TextField
                label="Valor recuperado (R$)"
                size="small"
                type="number"
                slotProps={{ htmlInput: { step: '0.01', min: '0.01' } }}
                value={recValor}
                onChange={(e) => {
                  setRecValor(e.target.value)
                  if (erroRecValor) setErroRecValor(null)
                }}
                error={Boolean(erroRecValor)}
                helperText={erroRecValor ?? 'Informe um valor maior que zero.'}
                disabled={mutacaoCriarRecuperacao.isPending}
                fullWidth
              />
              <TextField
                label="Data da recuperação"
                type="date"
                size="small"
                value={recData}
                onChange={(e) => {
                  setRecData(e.target.value)
                  if (erroRecData) setErroRecData(null)
                }}
                slotProps={{ inputLabel: { shrink: true } }}
                error={Boolean(erroRecData)}
                helperText={erroRecData ?? undefined}
                disabled={mutacaoCriarRecuperacao.isPending}
                fullWidth
              />
            </Box>
            <TextField
              label="Descrição da recuperação"
              size="small"
              multiline
              minRows={2}
              value={recDescricao}
              onChange={(e) => {
                setRecDescricao(e.target.value)
                if (erroRecDesc) setErroRecDesc(null)
              }}
              error={Boolean(erroRecDesc)}
              helperText={erroRecDesc ?? `Mínimo de ${MIN_DESCRICAO} caracteres.`}
              disabled={mutacaoCriarRecuperacao.isPending}
              fullWidth
            />
            {auditoria.atividades.length > 0 && (
              <TextField
                select
                label="Atividade vinculada (opcional)"
                size="small"
                value={recAtividadeId}
                onChange={(e) =>
                  setRecAtividadeId(e.target.value === '' ? '' : Number(e.target.value))
                }
                disabled={mutacaoCriarRecuperacao.isPending}
                fullWidth
              >
                <MenuItem value="">Nenhuma</MenuItem>
                {auditoria.atividades.map((at) => (
                  <MenuItem key={at.id} value={at.id}>
                    {at.atividade_desc}
                  </MenuItem>
                ))}
              </TextField>
            )}
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Button
                variant="contained"
                color="success"
                size="small"
                disabled={mutacaoCriarRecuperacao.isPending}
                onClick={aoSubmeterRecuperacao}
                sx={{ fontWeight: 600 }}
              >
                {mutacaoCriarRecuperacao.isPending ? 'Salvando…' : 'Registrar recuperação'}
              </Button>
              <Button
                size="small"
                disabled={mutacaoCriarRecuperacao.isPending}
                onClick={() => setFormRecAberto(false)}
                sx={{ fontWeight: 600 }}
              >
                Cancelar
              </Button>
            </Box>
          </Stack>
        </Paper>
      )}

      <Box
        sx={{
          display: 'grid',
          gap: 2.5,
          gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' },
        }}
      >
        <Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75, mb: 1 }}>
            <PendingActionsOutlinedIcon fontSize="small" color="warning" />
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Pendências vinculadas ({pendencias.length})
            </Typography>
          </Box>
          {consultaPendencias.isLoading ? (
            <Skeleton variant="rounded" height={56} />
          ) : consultaPendencias.error ? (
            <Alert severity="error">Não foi possível carregar as pendências desta auditoria.</Alert>
          ) : pendencias.length === 0 ? (
            <Typography variant="body2" color="text.secondary">
              Nenhuma pendência registrada nesta auditoria.
            </Typography>
          ) : (
            <Stack divider={<Divider flexItem />} spacing={1}>
              {pendencias.map((p) => {
                const meta = META_SITUACAO[p.situacao]
                return (
                  <Box key={p.id} sx={{ py: 0.5 }}>
                    <Box
                      sx={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: 1,
                        mb: 0.25,
                      }}
                    >
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {p.descricao}
                      </Typography>
                      <Chip
                        label={meta.rotulo}
                        color={meta.cor}
                        size="small"
                        variant="outlined"
                        sx={{ fontWeight: 600 }}
                      />
                    </Box>
                    {p.evolucao && (
                      <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                        Evolução: {p.evolucao}
                      </Typography>
                    )}
                  </Box>
                )
              })}
            </Stack>
          )}
        </Box>

        <Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75, mb: 1 }}>
            <AccountBalanceWalletOutlinedIcon fontSize="small" color="success" />
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Recuperações financeiras ({recuperacoes.length})
            </Typography>
          </Box>
          {consultaRecuperacoes.isLoading ? (
            <Skeleton variant="rounded" height={56} />
          ) : consultaRecuperacoes.error ? (
            <Alert severity="error">
              Não foi possível carregar as recuperações financeiras desta auditoria.
            </Alert>
          ) : recuperacoes.length === 0 ? (
            <Typography variant="body2" color="text.secondary">
              Nenhuma recuperação financeira registrada nesta auditoria.
            </Typography>
          ) : (
            <Stack divider={<Divider flexItem />} spacing={1}>
              {recuperacoes.map((r) => (
                <Box
                  key={r.id}
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 1,
                    py: 0.5,
                  }}
                >
                  <Box sx={{ minWidth: 0, flex: 1 }}>
                    <Typography
                      variant="body2"
                      sx={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums', color: 'success.dark' }}
                    >
                      {formatarMoedaBrl(r.valor)} · {formatarData(r.data_recuperacao)}
                    </Typography>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                      {r.descricao}
                    </Typography>
                  </Box>
                  <Tooltip title="Remover recuperação">
                    <IconButton
                      size="small"
                      color="error"
                      aria-label={`Remover recuperação de ${formatarMoedaBrl(r.valor)}`}
                      onClick={() => setRecParaRemover(r)}
                    >
                      <DeleteOutlinedIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </Box>
              ))}
            </Stack>
          )}
        </Box>
      </Box>

      <Dialog
        open={Boolean(recParaRemover)}
        onClose={() => {
          if (!mutacaoRemoverRec.isPending) setRecParaRemover(null)
        }}
        maxWidth="xs"
        fullWidth
        aria-labelledby="titulo-remover-recuperacao"
      >
        <DialogTitle id="titulo-remover-recuperacao" sx={{ fontWeight: 600 }}>
          Remover recuperação financeira
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            Confirma a remoção do registro de{' '}
            <strong>{recParaRemover ? formatarMoedaBrl(recParaRemover.valor) : ''}</strong>?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button
            disabled={mutacaoRemoverRec.isPending}
            onClick={() => setRecParaRemover(null)}
            sx={{ fontWeight: 600 }}
          >
            Cancelar
          </Button>
          <Button
            color="error"
            variant="contained"
            disabled={mutacaoRemoverRec.isPending}
            onClick={() => {
              if (recParaRemover) mutacaoRemoverRec.mutate(recParaRemover.id)
            }}
            sx={{ fontWeight: 600 }}
          >
            {mutacaoRemoverRec.isPending ? 'Removendo…' : 'Confirmar remoção'}
          </Button>
        </DialogActions>
      </Dialog>
    </Paper>
  )
}
