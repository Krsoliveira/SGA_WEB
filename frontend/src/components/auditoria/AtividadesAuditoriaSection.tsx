import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import FormControlLabel from '@mui/material/FormControlLabel'
import MenuItem from '@mui/material/MenuItem'
import Switch from '@mui/material/Switch'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { atualizarAtividade } from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type { AtividadeAuditoria, AuditoriaDetalhe, SituacaoAtividade } from '../../types/api'
import {
  ROTULO_SITUACAO,
  SITUACOES_AVALIADAS,
  SITUACOES_EXIGEM_PLANO,
  rotuloSituacao,
} from '../../utils/situacaoAtividade'

type Props = {
  token: string
  auditoria: AuditoriaDetalhe
}

export function AtividadesAuditoriaSection({ token, auditoria }: Props) {
  const editavel = auditoria.status === 'EM_ELABORACAO'
  const queryClient = useQueryClient()

  const mutacao = useMutation({
    mutationFn: ({
      atividadeId,
      body,
    }: {
      atividadeId: number
      body: Parameters<typeof atualizarAtividade>[3]
    }) => atualizarAtividade(token, auditoria.id, atividadeId, body),
    onSuccess: (data) => {
      queryClient.setQueryData(['auditoria', auditoria.id], data)
    },
    onError: () => {
      queryClient.invalidateQueries({ queryKey: ['auditoria', auditoria.id] })
    },
  })

  const erroMsg =
    mutacao.error instanceof ApiError ? mutacao.error.message : mutacao.error ? 'Falha ao atualizar atividade.' : null

  return (
  <>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        Atividades ({auditoria.atividades.length})
      </Typography>
      <Alert severity="info" sx={{ mb: 2 }}>
        Defina a situação de cada atividade; não conformidade, recomendação e plano de ação podem ser
        preenchidos em seguida (obrigatórios apenas na submissão).
      </Alert>
      {erroMsg && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {erroMsg}
        </Alert>
      )}
      {auditoria.atividades.length === 0 ? (
        <Alert severity="info">Nenhuma atividade cadastrada ainda.</Alert>
      ) : (
        <Box sx={{ overflowX: 'auto' }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Descrição</TableCell>
                <TableCell>Situação</TableCell>
                {editavel && <TableCell>Não realizada nesta visita</TableCell>}
              </TableRow>
            </TableHead>
            <TableBody>
              {auditoria.atividades.map((at) => (
                <LinhaAtividade
                  key={at.id}
                  atividade={at}
                  editavel={editavel}
                  salvando={mutacao.isPending}
                  onSalvar={(body) => mutacao.mutate({ atividadeId: at.id, body })}
                />
              ))}
            </TableBody>
          </Table>
        </Box>
      )}
    </>
  )
}

function LinhaAtividade({
  atividade,
  editavel,
  salvando,
  onSalvar,
}: {
  atividade: AtividadeAuditoria
  editavel: boolean
  salvando: boolean
  onSalvar: (body: Parameters<typeof atualizarAtividade>[3]) => void
}) {
  const [situacaoSelecionada, setSituacaoSelecionada] = useState(atividade.situacao)
  useEffect(() => {
    setSituacaoSelecionada(atividade.situacao)
  }, [atividade.id, atividade.situacao])

  const exigeNc = SITUACOES_EXIGEM_PLANO.includes(situacaoSelecionada)

  if (!editavel) {
    return (
      <TableRow>
        <TableCell>{atividade.atividade_desc}</TableCell>
        <TableCell>
          {atividade.nao_realizada_nesta_visita ? (
            <Typography variant="body2" color="text.secondary">
              Não realizada nesta visita ({rotuloSituacao(atividade.situacao)})
            </Typography>
          ) : (
            rotuloSituacao(atividade.situacao)
          )}
        </TableCell>
      </TableRow>
    )
  }

  return (
    <TableRow>
      <TableCell>
        <Typography variant="body2">{atividade.atividade_desc}</Typography>
        {exigeNc && (
          <Box sx={{ mt: 1, display: 'flex', flexDirection: 'column', gap: 1 }}>
            <TextField
              label="Não conformidade"
              size="small"
              defaultValue={atividade.nao_conformidade ?? ''}
              onBlur={(e) => {
                const v = e.target.value.trim()
                if (v !== (atividade.nao_conformidade ?? '')) onSalvar({ nao_conformidade: v })
              }}
              fullWidth
            />
            <TextField
              label="Recomendação"
              size="small"
              defaultValue={atividade.recomendacao ?? ''}
              onBlur={(e) => {
                const v = e.target.value.trim()
                if (v !== (atividade.recomendacao ?? '')) onSalvar({ recomendacao: v })
              }}
              fullWidth
            />
          </Box>
        )}
      </TableCell>
      <TableCell sx={{ minWidth: 220 }}>
        <TextField
          select
          size="small"
          label="Situação"
          value={situacaoSelecionada}
          disabled={salvando}
          onChange={(e) => {
            const situacao = e.target.value as SituacaoAtividade
            setSituacaoSelecionada(situacao)
            onSalvar({ situacao })
          }}
          fullWidth
        >
          <MenuItem value="PENDENTE">{ROTULO_SITUACAO.PENDENTE}</MenuItem>
          {SITUACOES_AVALIADAS.map((s) => (
            <MenuItem key={s} value={s}>
              {ROTULO_SITUACAO[s]}
            </MenuItem>
          ))}
        </TextField>
      </TableCell>
      <TableCell>
        <FormControlLabel
          control={
            <Switch
              checked={atividade.nao_realizada_nesta_visita}
              disabled={salvando || atividade.situacao === 'PENDENTE'}
              onChange={(_, checked) => onSalvar({ nao_realizada_nesta_visita: checked })}
              slotProps={{
                input: { 'aria-label': `Não realizada nesta visita: ${atividade.atividade_desc}` },
              }}
            />
          }
          label="Não realizada"
        />
      </TableCell>
    </TableRow>
  )
}