import ContentCopyIcon from '@mui/icons-material/ContentCopy'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import Tooltip from '@mui/material/Tooltip'
import CircularProgress from '@mui/material/CircularProgress'
import Link from '@mui/material/Link'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useMemo, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import {
  criarCatalogoAtividade,
  listarCatalogoAtividades,
  listarTiposNegocio,
} from '../../api/identidade'
import { ApiError } from '../../api/client'
import { AppShell } from '../../components/AppShell'
import { useAuth } from '../../auth/useAuth'

export function CatalogoAtividadesPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [tipoId, setTipoId] = useState<number | ''>('')
  const [titulo, setTitulo] = useState('')
  const [descricao, setDescricao] = useState('')

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
  })

  const tipoGeralId = useMemo(() => {
    const geral = tiposQuery.data?.items.find((t) => t.codigo === 'GERAL')
    return geral?.id
  }, [tiposQuery.data])

  useEffect(() => {
    if (tipoId !== '' || !tipoGeralId) return
    setTipoId(tipoGeralId)
  }, [tipoGeralId, tipoId])

  const catalogoQuery = useQuery({
    queryKey: ['catalogo-atividades', tipoId],
    enabled: Boolean(token),
    queryFn: () => listarCatalogoAtividades(token!, tipoId === '' ? undefined : tipoId),
  })

  const criarMutation = useMutation({
    mutationFn: () =>
      criarCatalogoAtividade(token!, {
        tipo_negocio_id: Number(tipoId),
        titulo: titulo.trim(),
        descricao: descricao.trim() || undefined,
        peso: '1.0',
      }),
    onSuccess: () => {
      setTitulo('')
      setDescricao('')
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
    },
  })

  const erroCriar =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível incluir a atividade no catálogo.'
        : null

  const tipoSelecionado = tiposQuery.data?.items.find((t) => t.id === tipoId)

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 1, fontWeight: 700 }}>
        Atividades padrão (catálogo)
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Cadastre aqui as atividades reutilizáveis. Cada item pertence a um{' '}
        <strong>tipo de negócio</strong> — use <strong>GERAL</strong> para atividades comuns a
        todas as unidades. Depois, vincule o pacote em{' '}
        <Link component={RouterLink} to="/admin/filiais">
          Unidades (filiais)
        </Link>
        . O UUID permanece estável para comparativo entre visitas.
      </Typography>

      <Paper sx={{ p: 2, mb: 3 }}>
        <Typography variant="subtitle2" sx={{ mb: 1.5 }}>
          Nova atividade no catálogo
        </Typography>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'flex-end' }}>
          <TextField
            select
            label="Tipo de negócio"
            size="small"
            sx={{ minWidth: 220 }}
            value={tipoId}
            onChange={(e) => setTipoId(e.target.value === '' ? '' : Number(e.target.value))}
            helperText={
              tipoSelecionado?.codigo === 'GERAL'
                ? 'Catálogo geral — ideal para a maioria dos testes'
                : 'Atividades só entram em filiais do mesmo tipo'
            }
          >
            <MenuItem value="">Selecione…</MenuItem>
            {tiposQuery.data?.items.map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            label="Título da atividade"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            size="small"
            sx={{ minWidth: 240 }}
            required
          />
          <TextField
            label="Procedimento / descrição (opcional)"
            value={descricao}
            onChange={(e) => setDescricao(e.target.value)}
            size="small"
            sx={{ minWidth: 280, flex: 1 }}
            multiline
            minRows={1}
          />
          <Button
            variant="contained"
            disabled={tipoId === '' || !titulo.trim() || criarMutation.isPending}
            onClick={() => criarMutation.mutate()}
          >
            {criarMutation.isPending ? 'Salvando…' : 'Cadastrar atividade'}
          </Button>
        </Box>
        {erroCriar && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erroCriar}
          </Alert>
        )}
      </Paper>

      <Box sx={{ mb: 1, display: 'flex', gap: 2, alignItems: 'center' }}>
        <TextField
          select
          label="Filtrar listagem"
          size="small"
          sx={{ minWidth: 220 }}
          value={tipoId}
          onChange={(e) => setTipoId(e.target.value === '' ? '' : Number(e.target.value))}
        >
          <MenuItem value="">Todos os tipos</MenuItem>
          {tiposQuery.data?.items.map((t) => (
            <MenuItem key={t.id} value={t.id}>
              {t.codigo} — {t.nome}
            </MenuItem>
          ))}
        </TextField>
      </Box>

      {catalogoQuery.isLoading && <CircularProgress />}
      {catalogoQuery.data && (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Tipo</TableCell>
              <TableCell>Identificador (UUID)</TableCell>
              <TableCell>Título</TableCell>
              <TableCell>Peso</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {catalogoQuery.data.items.length === 0 && (
              <TableRow>
                <TableCell colSpan={4}>
                  <Typography variant="body2" color="text.secondary">
                    Nenhuma atividade neste filtro. Cadastre acima ou altere o tipo.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
            {catalogoQuery.data.items.map((c) => (
              <TableRow key={c.id}>
                <TableCell>
                  {tiposQuery.data?.items.find((t) => t.id === c.tipo_negocio_id)?.codigo ?? c.tipo_negocio_id}
                </TableCell>
                <TableCell sx={{ fontFamily: 'monospace', fontSize: 12 }}>
                  {c.uuid}
                  <Tooltip title="Copiar UUID">
                    <IconButton
                      size="small"
                      aria-label={`Copiar UUID de ${c.titulo}`}
                      onClick={() => void navigator.clipboard.writeText(c.uuid)}
                    >
                      <ContentCopyIcon fontSize="inherit" />
                    </IconButton>
                  </Tooltip>
                </TableCell>
                <TableCell>{c.titulo}</TableCell>
                <TableCell>{c.peso}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </AppShell>
  )
}