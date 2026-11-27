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
      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Typography variant="subtitle2" sx={{ mb: 1.5, fontWeight: 600 }}>
          Novo tipo de negócio
        </Typography>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'flex-start' }}>
          <TextField
            label="Código"
            value={codigo}
            onChange={(e) => setCodigo(e.target.value)}
            size="small"
            sx={{ minWidth: 180 }}
          />
          <TextField
            label="Nome"
            value={nome}
            onChange={(e) => setNome(e.target.value)}
            size="small"
            sx={{ minWidth: 260, flex: { xs: '1 1 100%', sm: '0 1 320px' } }}
          />
          <Button
            variant="contained"
            disabled={!codigo.trim() || !nome.trim() || criarMutation.isPending}
            onClick={() => criarMutation.mutate()}
            sx={{ height: 40, px: 2.5 }}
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
      {tiposQuery.isError && (
        <Alert severity="error" sx={{ mb: 2 }}>
          Falha ao carregar tipos.
        </Alert>
      )}
      <Paper sx={{ overflow: 'hidden' }}>
        {tiposQuery.isLoading ? (
          <Box sx={{ p: 4, display: 'flex', justifyContent: 'center' }}>
            <CircularProgress size={28} />
          </Box>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ width: 160 }}>Código</TableCell>
                <TableCell>Nome</TableCell>
                <TableCell sx={{ width: 96 }}>Ativo</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(tiposQuery.data?.items ?? []).map((t) => (
                <TableRow key={t.id} hover>
                  <TableCell sx={{ fontWeight: 600 }}>{t.codigo}</TableCell>
                  <TableCell>{t.nome}</TableCell>
                  <TableCell>{t.ativa ? 'Sim' : 'Não'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Paper>
    </AppShell>
  )
}