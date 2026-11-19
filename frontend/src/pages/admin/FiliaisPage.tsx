import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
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
import { criarFilial, listarFiliais } from '../../api/cadastros'
import { ApiError } from '../../api/client'
import { listarTiposNegocio } from '../../api/identidade'
import { useAuth } from '../../auth/useAuth'
import { AppShell } from '../../components/AppShell'

export function FiliaisPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [nome, setNome] = useState('')
  const [cidade, setCidade] = useState('')
  const [tipoId, setTipoId] = useState<number | ''>('')

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
  })

  const filiaisQuery = useQuery({
    queryKey: ['filiais', 'admin'],
    enabled: Boolean(token),
    queryFn: () => listarFiliais(token!),
  })

  const criarMutation = useMutation({
    mutationFn: () =>
      criarFilial(token!, {
        nome: nome.trim(),
        cidade: cidade.trim(),
        tipo_negocio_id: Number(tipoId),
      }),
    onSuccess: () => {
      setNome('')
      setCidade('')
      void queryClient.invalidateQueries({ queryKey: ['filiais'] })
    },
  })

  const erro =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível criar a filial.'
        : null

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 1, fontWeight: 700 }}>
        Unidades (filiais)
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Necessárias para abrir um novo relatório de auditoria.
      </Typography>
      <Paper sx={{ p: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'flex-end' }}>
          <TextField label="Nome" size="small" value={nome} onChange={(e) => setNome(e.target.value)} />
          <TextField label="Cidade" size="small" value={cidade} onChange={(e) => setCidade(e.target.value)} />
          <TextField
            select
            label="Tipo de negócio"
            size="small"
            sx={{ minWidth: 200 }}
            value={tipoId}
            onChange={(e) => setTipoId(e.target.value === '' ? '' : Number(e.target.value))}
          >
            {(tiposQuery.data?.items ?? []).map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>
          <Button
            variant="contained"
            disabled={
              !nome.trim() ||
              !cidade.trim() ||
              tipoId === '' ||
              criarMutation.isPending
            }
            onClick={() => criarMutation.mutate()}
          >
            {criarMutation.isPending ? 'Salvando…' : 'Incluir filial'}
          </Button>
        </Box>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
          </Alert>
        )}
      </Paper>
      {filiaisQuery.isLoading ? (
        <CircularProgress size={28} />
      ) : (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Nome</TableCell>
              <TableCell>Cidade</TableCell>
              <TableCell>Tipo negócio</TableCell>
              <TableCell>Ativa</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {(filiaisQuery.data?.items ?? []).map((f) => (
              <TableRow key={f.id}>
                <TableCell>{f.nome}</TableCell>
                <TableCell>{f.cidade}</TableCell>
                <TableCell>{f.tipo_negocio_id}</TableCell>
                <TableCell>{f.ativa ? 'Sim' : 'Não'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </AppShell>
  )
}