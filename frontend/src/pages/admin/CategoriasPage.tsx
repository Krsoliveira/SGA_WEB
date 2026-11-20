import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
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
import { criarCategoria, listarCategorias } from '../../api/cadastros'
import { ApiError } from '../../api/client'
import { useAuth } from '../../auth/useAuth'
import { AppShell } from '../../components/AppShell'

export function CategoriasPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [nome, setNome] = useState('')

  const categoriasQuery = useQuery({
    queryKey: ['categorias', 'admin'],
    enabled: Boolean(token),
    queryFn: () => listarCategorias(token!),
  })

  const criarMutation = useMutation({
    mutationFn: () => criarCategoria(token!, { nome: nome.trim() }),
    onSuccess: () => {
      setNome('')
      void queryClient.invalidateQueries({ queryKey: ['categorias'] })
    },
  })

  const erro =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível criar a categoria.'
        : null

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 1, fontWeight: 700 }}>
        Categorias de auditoria
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Classificação do relatório (ex.: Caixa, Operações).
      </Typography>
      <Paper sx={{ p: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'flex-end' }}>
          <TextField
            label="Nome"
            size="small"
            value={nome}
            onChange={(e) => setNome(e.target.value)}
            sx={{ minWidth: 260 }}
          />
          <Button
            variant="contained"
            disabled={!nome.trim() || criarMutation.isPending}
            onClick={() => criarMutation.mutate()}
          >
            {criarMutation.isPending ? 'Salvando…' : 'Incluir categoria'}
          </Button>
        </Box>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
          </Alert>
        )}
      </Paper>
      {categoriasQuery.isLoading ? (
        <CircularProgress size={28} />
      ) : (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Código</TableCell>
              <TableCell>Nome</TableCell>
              <TableCell>Ativa</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {(categoriasQuery.data?.items ?? []).map((c) => (
              <TableRow key={c.id}>
                <TableCell>{c.codigo}</TableCell>
                <TableCell>{c.nome}</TableCell>
                <TableCell>{c.ativa ? 'Sim' : 'Não'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </AppShell>
  )
}