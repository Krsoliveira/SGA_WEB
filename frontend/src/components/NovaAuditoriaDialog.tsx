import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Checkbox from '@mui/material/Checkbox'
import CircularProgress from '@mui/material/CircularProgress'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import FormControlLabel from '@mui/material/FormControlLabel'
import FormGroup from '@mui/material/FormGroup'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { criarAuditoria } from '../api/auditorias'
import { listarCategoriasAtivas, listarFiliaisAtivas } from '../api/cadastros'
import { ApiError } from '../api/client'
import { listarCatalogoAtividades } from '../api/identidade'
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
  const [somenteAuditoria, setSomenteAuditoria] = useState<Set<number>>(new Set())
  const [perpetuarUnidade, setPerpetuarUnidade] = useState<Set<number>>(new Set())

  const filiais = useQuery({
    queryKey: ['filiais', 'ativas'],
    queryFn: () => listarFiliaisAtivas(token!),
    enabled: aberto && !!token,
  })
  const categorias = useQuery({
    queryKey: ['categorias', 'ativas'],
    queryFn: () => listarCategoriasAtivas(token!),
    enabled: aberto && !!token,
  })

  const filialSel = useMemo(
    () => (filiais.data?.items ?? []).find((f) => f.id === filialId),
    [filiais.data, filialId],
  )

  const catalogo = useQuery({
    queryKey: ['catalogo', 'nova-auditoria', filialSel?.tipo_negocio_id],
    enabled: aberto && !!token && !!filialSel,
    queryFn: () => listarCatalogoAtividades(token!, filialSel!.tipo_negocio_id),
  })

  const itensCatalogo = useMemo(
    () => (catalogo.data?.items ?? []).filter((c) => c.ativa),
    [catalogo.data],
  )

  const toggleSomente = (id: number) => {
    setSomenteAuditoria((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else {
        next.add(id)
        setPerpetuarUnidade((p) => {
          const n = new Set(p)
          n.delete(id)
          return n
        })
      }
      return next
    })
  }

  const togglePerpetuar = (id: number) => {
    setPerpetuarUnidade((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else {
        next.add(id)
        setSomenteAuditoria((s) => {
          const n = new Set(s)
          n.delete(id)
          return n
        })
      }
      return next
    })
  }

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
        catalogo_somente_auditoria_ids: [...somenteAuditoria],
        catalogo_perpetuar_unidade_ids: [...perpetuarUnidade],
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
      setSomenteAuditoria(new Set())
      setPerpetuarUnidade(new Set())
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
                onChange={(e) => {
                  setFilialId(Number(e.target.value))
                  setSomenteAuditoria(new Set())
                  setPerpetuarUnidade(new Set())
                }}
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
              {filialId !== '' && (
                <Box>
                  <Typography variant="subtitle2" sx={{ mb: 0.5 }}>
                    Pacote da unidade
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                    Atividades já vinculadas à filial entram automaticamente. Abaixo, inclua extras do
                    catálogo (só esta auditoria ou também nas próximas).
                  </Typography>
                  {catalogo.isLoading && <CircularProgress size={22} />}
                  {itensCatalogo.length > 0 && (
                    <FormGroup>
                      {itensCatalogo.map((item) => (
                        <Box key={item.id} sx={{ display: 'flex', flexWrap: 'wrap', gap: 0, ml: 0 }}>
                          <Typography variant="body2" sx={{ width: '100%', fontWeight: 500 }}>
                            {item.titulo}
                          </Typography>
                          <FormControlLabel
                            control={
                              <Checkbox
                                size="small"
                                checked={somenteAuditoria.has(item.id)}
                                onChange={() => toggleSomente(item.id)}
                              />
                            }
                            label="Só esta auditoria"
                          />
                          <FormControlLabel
                            control={
                              <Checkbox
                                size="small"
                                checked={perpetuarUnidade.has(item.id)}
                                onChange={() => togglePerpetuar(item.id)}
                              />
                            }
                            label="Incluir no pacote da unidade"
                          />
                        </Box>
                      ))}
                    </FormGroup>
                  )}
                </Box>
              )}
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