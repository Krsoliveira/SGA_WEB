import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { criarAtividade } from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type { AuditoriaDetalhe } from '../../types/api'

type Props = {
  token: string
  auditoriaId: number
}

export function NovaAtividadeForm({ token, auditoriaId }: Props) {
  const queryClient = useQueryClient()
  const [descricao, setDescricao] = useState('')
  const [testes, setTestes] = useState('')
  const [observacao, setObservacao] = useState('')

  const salvar = useMutation({
    mutationFn: () =>
      criarAtividade(token, auditoriaId, {
        atividade_desc: descricao.trim(),
        testes_realizados: testes.trim() || undefined,
        observacao_resumo: observacao.trim() || undefined,
        situacao: 'PENDENTE',
      }),
    onSuccess: (data: AuditoriaDetalhe) => {
      queryClient.setQueryData(['auditoria', auditoriaId], data)
      setDescricao('')
      setTestes('')
      setObservacao('')
    },
  })

  const erro =
    salvar.error instanceof ApiError
      ? salvar.error.message
      : salvar.error
        ? 'Não foi possível incluir a atividade.'
        : null

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        Atividade extra (fora do catálogo padrão)
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Use para procedimentos pontuais desta visita. Itens do catálogo entram pela unidade ou na
        abertura da auditoria.
      </Typography>
      <Box
        component="form"
        sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
        onSubmit={(e) => {
          e.preventDefault()
          if (descricao.trim().length >= 3) salvar.mutate()
        }}
      >
        <TextField
          label="Descrição da atividade"
          required
          value={descricao}
          onChange={(e) => setDescricao(e.target.value)}
          fullWidth
          size="small"
        />
        <TextField
          label="Testes realizados"
          multiline
          minRows={2}
          value={testes}
          onChange={(e) => setTestes(e.target.value)}
          fullWidth
          size="small"
        />
        <TextField
          label="Observações / resumo"
          multiline
          minRows={2}
          value={observacao}
          onChange={(e) => setObservacao(e.target.value)}
          fullWidth
          size="small"
        />
        {erro && <Alert severity="error">{erro}</Alert>}
        <Box>
          <Button
            type="submit"
            variant="outlined"
            disabled={descricao.trim().length < 3 || salvar.isPending}
          >
            {salvar.isPending ? 'Salvando…' : 'Incluir atividade'}
          </Button>
        </Box>
      </Box>
    </Paper>
  )
}