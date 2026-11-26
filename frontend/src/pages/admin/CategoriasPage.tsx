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
      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Typography variant="subtitle2" sx={{ mb: 1.5, fontWeight: 600 }}>
          Nova categoria
        </Typography>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'flex-start' }}>
          <TextField
            label="Nome"
            size="small"
            value={nome}
            onChange={(e) => setNome(e.target.value)}
            sx={{ minWidth: 280, flex: { xs: '1 1 100%', sm: '0 1 360px' } }}
          />
          <Button
            variant="contained"
            disabled={!nome.trim() || criarMutation.isPending}
            onClick={() => criarMutation.mutate()}
            sx={{ height: 40, px: 2.5 }}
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
      <Paper sx={{ overflow: 'hidden' }}>
        {categoriasQuery.isLoading ? (
          <Box sx={{ p: 4, display: 'flex', justifyContent: 'center' }}>
            <CircularProgress size={28} />
          </Box>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ width: 96 }}>Código</TableCell>
                <TableCell>Nome</TableCell>
                <TableCell sx={{ width: 96 }}>Ativa</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(categoriasQuery.data?.items ?? []).length === 0 && (
                <TableRow>
                  <TableCell colSpan={3} sx={{ py: 3 }}>
                    <Typography variant="body2" color="text.secondary">
                      Nenhuma categoria cadastrada.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
              {(categoriasQuery.data?.items ?? []).map((c) => (
                <TableRow key={c.id} hover>
                  <TableCell sx={{ fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}>
                    {c.codigo}
                  </TableCell>
                  <TableCell>{c.nome}</TableCell>
                  <TableCell>{c.ativa ? 'Sim' : 'Não'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Paper>
    </AppShell>
  )
}