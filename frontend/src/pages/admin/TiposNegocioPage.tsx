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
import { criarTipoNegocio, listarTiposNegocio } from '../../api/identidade'
import { ApiError } from '../../api/client'
import { AppShell } from '../../components/AppShell'
import { useAuth } from '../../auth/useAuth'

export function TiposNegocioPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [codigo, setCodigo] = useState('')
  const [nome, setNome] = useState('')

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
  })

  const criarMutation = useMutation({
    mutationFn: () => criarTipoNegocio(token!, { codigo, nome, ativa: true }),
    onSuccess: () => {
      setCodigo('')
      setNome('')
      void queryClient.invalidateQueries({ queryKey: ['tipos-negocio'] })
    },
  })

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 2, fontWeight: 700 }}>
        Tipos de negócio
      </Typography>
      <Paper sx={{ p: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'flex-end' }}>
          <TextField label="Código" value={codigo} onChange={(e) => setCodigo(e.target.value)} size="small" />
          <TextField label="Nome" value={nome} onChange={(e) => setNome(e.target.value)} size="small" sx={{ minWidth: 220 }} />
          <Button
            variant="contained"
            disabled={!codigo.trim() || !nome.trim() || criarMutation.isPending}
            onClick={() => criarMutation.mutate()}
          >
            {criarMutation.isPending ? 'Salvando…' : 'Incluir tipo'}
          </Button>
        </Box>
        {criarMutation.isError && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {criarMutation.error instanceof ApiError
              ? criarMutation.error.message
              : 'Não foi possível criar o tipo de negócio.'}
          </Alert>
        )}
      </Paper>
      {tiposQuery.isLoading && <CircularProgress />}
      {tiposQuery.isError && <Alert severity="error">Falha ao carregar tipos.</Alert>}
      {tiposQuery.data && (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Código</TableCell>
              <TableCell>Nome</TableCell>
              <TableCell>Ativo</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {tiposQuery.data.items.map((t) => (
              <TableRow key={t.id}>
                <TableCell>{t.codigo}</TableCell>
                <TableCell>{t.nome}</TableCell>
                <TableCell>{t.ativa ? 'Sim' : 'Não'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </AppShell>
  )
}