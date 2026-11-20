import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  aprovarAuditoria,
  concluirAuditoria,
  rejeitarAuditoria,
  submeterAuditoria,
} from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type { AuditoriaDetalhe, Role, StatusAuditoria } from '../../types/api'

const MIN_NOTAS_REVISAO = 10

type Props = {
  token: string
  auditoria: AuditoriaDetalhe
  role: Role
  usuarioId: number
}

function podeSubmeter(a: AuditoriaDetalhe, role: Role, usuarioId: number) {
  if (a.status !== 'EM_ELABORACAO') return false
  if (role === 'ADMIN') return true
  if (role === 'MANAGER') return true
  return role === 'AUDITOR' && a.realizado_por_id === usuarioId
}

function podeRevisar(a: AuditoriaDetalhe, role: Role) {
  return a.status === 'PENDENTE_REVISAO' && (role === 'MANAGER' || role === 'ADMIN')
}

function podeConcluir(a: AuditoriaDetalhe, role: Role, usuarioId: number) {
  if (a.status !== 'APROVADO') return false
  if (role === 'ADMIN' || role === 'MANAGER') return true
  return role === 'AUDITOR' && a.realizado_por_id === usuarioId
}

const rotuloProximaAcao: Record<StatusAuditoria, string> = {
  EM_ELABORACAO: 'Submeta o relatório quando todas as atividades estiverem avaliadas.',
  PENDENTE_REVISAO: 'Aguardando aprovação ou devolução pelo revisor.',
  APROVADO: 'Registre o contexto da apresentação e conclua o relatório.',
  CONCLUIDO: 'Relatório arquivado — alterações não são permitidas.',
}

export function WorkflowAuditoriaSection({ token, auditoria, role, usuarioId }: Props) {
  const queryClient = useQueryClient()
  const [erro, setErro] = useState<string | null>(null)
  const [dialogRejeitar, setDialogRejeitar] = useState(false)
  const [dialogConcluir, setDialogConcluir] = useState(false)
  const [notasRevisao, setNotasRevisao] = useState('')
  const [contexto, setContexto] = useState('')

  const atualizarCache = (data: AuditoriaDetalhe) => {
    queryClient.setQueryData(['auditoria', auditoria.id], data)
    void queryClient.invalidateQueries({ queryKey: ['comparativo-visita', auditoria.id] })
    void queryClient.invalidateQueries({ queryKey: ['lista'] })
    void queryClient.invalidateQueries({ queryKey: ['resumo'] })
  }

  const mutation = useMutation({
    mutationFn: async (acao: 'submeter' | 'aprovar' | 'rejeitar' | 'concluir') => {
      switch (acao) {
        case 'submeter':
          return submeterAuditoria(token, auditoria.id)
        case 'aprovar':
          return aprovarAuditoria(token, auditoria.id)
        case 'rejeitar':
          return rejeitarAuditoria(token, auditoria.id, {
            notas_revisao: notasRevisao.trim(),
          })
        case 'concluir':
          return concluirAuditoria(token, auditoria.id, {
            contexto_apresentacao: contexto.trim(),
          })
      }
    },
    onSuccess: (data) => {
      setErro(null)
      setDialogRejeitar(false)
      setDialogConcluir(false)
      setNotasRevisao('')
      setContexto('')
      atualizarCache(data)
    },
    onError: (e: unknown) => {
      setErro(e instanceof ApiError ? e.message : 'Não foi possível concluir a ação.')
    },
  })

  const mostrarSubmeter = podeSubmeter(auditoria, role, usuarioId)
  const mostrarRevisar = podeRevisar(auditoria, role)
  const mostrarConcluir = podeConcluir(auditoria, role, usuarioId)

  return (
    <>
      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
          Fluxo do relatório
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          {rotuloProximaAcao[auditoria.status]}
        </Typography>
        {erro && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {erro}
          </Alert>
        )}
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
          {mostrarSubmeter && (
            <Button
              variant="contained"
              disabled={mutation.isPending}
              onClick={() => mutation.mutate('submeter')}
            >
              {mutation.isPending ? 'Enviando…' : 'Submeter para revisão'}
            </Button>
          )}
          {mostrarRevisar && (
            <>
              <Button
                variant="contained"
                color="success"
                disabled={mutation.isPending}
                onClick={() => mutation.mutate('aprovar')}
              >
                Aprovar relatório
              </Button>
              <Button
                variant="outlined"
                color="warning"
                disabled={mutation.isPending}
                onClick={() => setDialogRejeitar(true)}
              >
                Devolver para correção
              </Button>
            </>
          )}
          {mostrarConcluir && (
            <Button
              variant="contained"
              disabled={mutation.isPending}
              onClick={() => setDialogConcluir(true)}
            >
              Concluir relatório
            </Button>
          )}
        </Box>
      </Paper>

      <Dialog open={dialogRejeitar} onClose={() => setDialogRejeitar(false)} fullWidth maxWidth="sm">
        <DialogTitle>Devolver relatório</DialogTitle>
        <DialogContent>
          <TextField
            label="Notas de revisão"
            multiline
            minRows={4}
            fullWidth
            margin="normal"
            value={notasRevisao}
            onChange={(e) => setNotasRevisao(e.target.value)}
            helperText={`Mínimo de ${MIN_NOTAS_REVISAO} caracteres.`}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogRejeitar(false)}>Cancelar</Button>
          <Button
            variant="contained"
            color="warning"
            disabled={
              mutation.isPending || notasRevisao.trim().length < MIN_NOTAS_REVISAO
            }
            onClick={() => mutation.mutate('rejeitar')}
          >
            Devolver
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={dialogConcluir} onClose={() => setDialogConcluir(false)} fullWidth maxWidth="sm">
        <DialogTitle>Concluir relatório</DialogTitle>
        <DialogContent>
          <TextField
            label="Contexto da apresentação final"
            multiline
            minRows={4}
            fullWidth
            margin="normal"
            value={contexto}
            onChange={(e) => setContexto(e.target.value)}
            helperText="Descreva onde e como o relatório foi apresentado."
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogConcluir(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={mutation.isPending || !contexto.trim()}
            onClick={() => mutation.mutate('concluir')}
          >
            Confirmar conclusão
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}