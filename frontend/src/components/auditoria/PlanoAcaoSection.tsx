import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { atualizarPlanoAcao } from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type { AuditoriaDetalhe } from '../../types/api'
import { formatarData } from '../../utils/formatacao'

type Props = {
  token: string
  auditoria: AuditoriaDetalhe
}

export function PlanoAcaoSection({ token, auditoria }: Props) {
  const queryClient = useQueryClient()
  const plano = auditoria.plano_acao
  const editavel = auditoria.status === 'EM_ELABORACAO' && plano.exigido

  const [erro, setErro] = useState<string | null>(null)

  const salvar = useMutation({
    mutationFn: (body: { descricao_acoes: string; responsavel: string; prazo_alvo: string }) =>
      atualizarPlanoAcao(token, auditoria.id, body),
    onSuccess: (data) => {
      queryClient.setQueryData(['auditoria', auditoria.id], data)
      setErro(null)
    },
    onError: (e: unknown) => {
      setErro(e instanceof ApiError ? e.message : 'Não foi possível salvar o plano de ação.')
    },
  })

  if (!plano.exigido) {
    return (
      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
          Plano de ação
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Não há desvios que exijam plano de ação neste relatório.
        </Typography>
      </Paper>
    )
  }

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        Plano de ação
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Preencha quando houver ressalvas ou irregularidades nas atividades. Obrigatório somente ao
        submeter o relatório para revisão.
      </Typography>
      {editavel ? (
        <PlanoAcaoFormulario
          key={auditoria.atualizado_em}
          plano={plano}
          erro={erro}
          salvando={salvar.isPending}
          onSalvar={(body) => salvar.mutate(body)}
        />
      ) : (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          <Typography variant="body2">
            <strong>Ações:</strong> {plano.descricao_acoes ?? '—'}
          </Typography>
          <Typography variant="body2">
            <strong>Responsável:</strong> {plano.responsavel ?? '—'}
          </Typography>
          <Typography variant="body2">
            <strong>Prazo:</strong> {plano.prazo_alvo ? formatarData(plano.prazo_alvo) : '—'}
          </Typography>
        </Box>
      )}
    </Paper>
  )
}

function PlanoAcaoFormulario({
  plano,
  erro,
  salvando,
  onSalvar,
}: {
  plano: AuditoriaDetalhe['plano_acao']
  erro: string | null
  salvando: boolean
  onSalvar: (body: { descricao_acoes: string; responsavel: string; prazo_alvo: string }) => void
}) {
  const [descricao, setDescricao] = useState(plano.descricao_acoes ?? '')
  const [responsavel, setResponsavel] = useState(plano.responsavel ?? '')
  const [prazo, setPrazo] = useState(plano.prazo_alvo ?? '')

  return (
    <Box
      component="form"
      sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
      onSubmit={(e) => {
        e.preventDefault()
        onSalvar({
          descricao_acoes: descricao.trim(),
          responsavel: responsavel.trim(),
          prazo_alvo: prazo,
        })
      }}
    >
      <TextField
        label="Ações comprometidas"
        multiline
        minRows={3}
        value={descricao}
        onChange={(e) => setDescricao(e.target.value)}
        required
        fullWidth
      />
      <TextField
        label="Responsável"
        value={responsavel}
        onChange={(e) => setResponsavel(e.target.value)}
        required
        fullWidth
      />
      <TextField
        label="Prazo alvo"
        type="date"
        value={prazo}
        onChange={(e) => setPrazo(e.target.value)}
        slotProps={{ inputLabel: { shrink: true } }}
        required
        fullWidth
      />
      {erro && <Alert severity="error">{erro}</Alert>}
      <Box>
        <Button type="submit" variant="contained" disabled={salvando}>
          {salvando ? 'Salvando…' : 'Salvar plano de ação'}
        </Button>
      </Box>
    </Box>
  )
}