import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { criarAuditoria } from '../api/auditorias'
import { listarCategoriasAtivas, listarFiliaisAtivas } from '../api/cadastros'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'

type Props = {
  aberto: boolean
  onFechar: () => void
  onCriada: (auditoriaId: number) => void
}

function hojeIsoLocal(): string {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

export function NovaAuditoriaDialog({ aberto, onFechar, onCriada }: Props) {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [filialId, setFilialId] = useState<number | ''>('')
  const [categoriaId, setCategoriaId] = useState<number | ''>('')
  const [dataInicio, setDataInicio] = useState(hojeIsoLocal)
  const [dataPrevistaFim, setDataPrevistaFim] = useState('')

  const filiais = useQuery({
    queryKey: ['filiais', 'ativas'],
    queryFn: () => listarFiliaisAtivas(token!),
    enabled: aberto && !!token,
    staleTime: 5 * 60_000,
  })
  const categorias = useQuery({
    queryKey: ['categorias', 'ativas'],
    queryFn: () => listarCategoriasAtivas(token!),
    enabled: aberto && !!token,
    staleTime: 5 * 60_000,
  })

  const podeSalvar = useMemo(
    () => filialId !== '' && categoriaId !== '' && dataInicio.length > 0,
    [filialId, categoriaId, dataInicio],
  )

  const criar = useMutation({
    mutationFn: () =>
      criarAuditoria(token!, {
        filial_id: filialId as number,
        categoria_id: categoriaId as number,
        data_inicio: dataInicio,
        data_prevista_termino: dataPrevistaFim || undefined,
      }),
    onSuccess: async (auditoria) => {
      await queryClient.invalidateQueries({ queryKey: ['resumo'] })
      await queryClient.invalidateQueries({ queryKey: ['lista'] })
      onCriada(auditoria.id)
      onFechar()
      setFilialId('')
      setCategoriaId('')
      setDataInicio(hojeIsoLocal())
      setDataPrevistaFim('')
    },
  })

  const erroMsg =
    criar.error instanceof ApiError
      ? criar.error.message
      : criar.error
        ? 'Não foi possível criar a auditoria.'
        : null

  const carregandoCadastros = filiais.isLoading || categorias.isLoading

  return (
    <Dialog open={aberto} onClose={onFechar} fullWidth maxWidth="sm">
      <DialogTitle>Nova auditoria</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          {erroMsg && <Alert severity="error">{erroMsg}</Alert>}
          {carregandoCadastros ? (
            <CircularProgress size={28} />
          ) : (
            <>
              {(filiais.error || categorias.error) && (
                <Alert severity="error">Falha ao carregar filiais ou categorias.</Alert>
              )}
              <TextField
                select
                label="Filial"
                value={filialId}
                onChange={(e) => setFilialId(Number(e.target.value))}
                fullWidth
              >
                {(filiais.data?.items ?? []).map((f) => (
                  <MenuItem key={f.id} value={f.id}>
                    {f.codigo} — {f.nome} ({f.cidade})
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                select
                label="Categoria"
                value={categoriaId}
                onChange={(e) => setCategoriaId(Number(e.target.value))}
                fullWidth
              >
                {(categorias.data?.items ?? []).map((c) => (
                  <MenuItem key={c.id} value={c.id}>
                    {c.codigo} — {c.nome}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Data de início"
                type="date"
                value={dataInicio}
                onChange={(e) => setDataInicio(e.target.value)}
                fullWidth
                slotProps={{ inputLabel: { shrink: true } }}
              />
              <TextField
                label="Data prevista de término"
                type="date"
                value={dataPrevistaFim}
                onChange={(e) => setDataPrevistaFim(e.target.value)}
                fullWidth
                slotProps={{ inputLabel: { shrink: true } }}
              />
            </>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onFechar} disabled={criar.isPending}>
          Cancelar
        </Button>
        <Button
          variant="contained"
          disabled={!podeSalvar || criar.isPending || carregandoCadastros}
          onClick={() => criar.mutate()}
        >
          {criar.isPending ? 'Salvando…' : 'Criar'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}