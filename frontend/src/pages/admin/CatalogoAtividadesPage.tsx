import ContentCopyIcon from '@mui/icons-material/ContentCopy'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import Tooltip from '@mui/material/Tooltip'
import CircularProgress from '@mui/material/CircularProgress'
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
import { useState } from 'react'
import {
  criarCatalogoAtividade,
  listarCatalogoAtividades,
  listarTiposNegocio,
} from '../../api/identidade'
import { AppShell } from '../../components/AppShell'
import { useAuth } from '../../auth/useAuth'

export function CatalogoAtividadesPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [tipoId, setTipoId] = useState<number | ''>('')
  const [titulo, setTitulo] = useState('')

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
  })

  const catalogoQuery = useQuery({
    queryKey: ['catalogo-atividades', tipoId],
    enabled: Boolean(token),
    queryFn: () => listarCatalogoAtividades(token!, tipoId === '' ? undefined : tipoId),
  })

  const criarMutation = useMutation({
    mutationFn: () =>
      criarCatalogoAtividade(token!, {
        tipo_negocio_id: Number(tipoId),
        titulo,
        peso: '1.0',
      }),
    onSuccess: () => {
      setTitulo('')
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
    },
  })

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 1, fontWeight: 700 }}>
        Catálogo de atividades padrão
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        O identificador UUID permanece estável entre auditorias (comparativo e histórico). Vincule itens
        às unidades no cadastro de filiais; aqui você mantém o catálogo mestre por tipo de negócio.
      </Typography>
      <Paper sx={{ p: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'flex-end' }}>
          <TextField
            select
            label="Tipo de negócio"
            size="small"
            sx={{ minWidth: 200 }}
            value={tipoId}
            onChange={(e) => setTipoId(e.target.value === '' ? '' : Number(e.target.value))}
          >
            <MenuItem value="">Todos</MenuItem>
            {tiposQuery.data?.items.map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>
          <TextField label="Título da atividade" value={titulo} onChange={(e) => setTitulo(e.target.value)} size="small" sx={{ minWidth: 260 }} />
          <Button
            variant="contained"
            disabled={tipoId === '' || !titulo.trim() || criarMutation.isPending}
            onClick={() => criarMutation.mutate()}
          >
            {criarMutation.isPending ? 'Salvando…' : 'Incluir no catálogo'}
          </Button>
        </Box>
      </Paper>
      {catalogoQuery.isLoading && <CircularProgress />}
      {catalogoQuery.data && (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Identificador (UUID)</TableCell>
              <TableCell>Título</TableCell>
              <TableCell>Peso</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {catalogoQuery.data.items.map((c) => (
              <TableRow key={c.id}>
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