import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Checkbox from '@mui/material/Checkbox'
import CircularProgress from '@mui/material/CircularProgress'
import FormControlLabel from '@mui/material/FormControlLabel'
import FormGroup from '@mui/material/FormGroup'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Link from '@mui/material/Link'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useMemo, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { criarFilial, listarFiliais } from '../../api/cadastros'
import { ApiError } from '../../api/client'
import { listarCatalogoAtividades, listarTiposNegocio } from '../../api/identidade'
import { useAuth } from '../../auth/useAuth'
import { AppShell } from '../../components/AppShell'

export function FiliaisPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [nome, setNome] = useState('')
  const [cidade, setCidade] = useState('')
  const [tipoId, setTipoId] = useState<number | ''>('')
  const [catalogoSelecionado, setCatalogoSelecionado] = useState<Set<number>>(new Set())

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
  })

  const catalogoQuery = useQuery({
    queryKey: ['catalogo-atividades', 'filial-form', tipoId],
    enabled: Boolean(token) && tipoId !== '',
    queryFn: () => listarCatalogoAtividades(token!, tipoId as number),
  })

  const filiaisQuery = useQuery({
    queryKey: ['filiais', 'admin'],
    enabled: Boolean(token),
    queryFn: () => listarFiliais(token!),
  })

  const itensCatalogo = useMemo(() => catalogoQuery.data?.items ?? [], [catalogoQuery.data])

  useEffect(() => {
    if (tipoId === '' || !catalogoQuery.data) {
      setCatalogoSelecionado(new Set())
      return
    }
    setCatalogoSelecionado(new Set(catalogoQuery.data.items.filter((c) => c.ativa).map((c) => c.id)))
  }, [tipoId, catalogoQuery.data])

  const criarMutation = useMutation({
    mutationFn: () =>
      criarFilial(token!, {
        nome: nome.trim(),
        cidade: cidade.trim(),
        tipo_negocio_id: Number(tipoId),
        catalogo_padrao_ids: [...catalogoSelecionado],
      }),
    onSuccess: () => {
      setNome('')
      setCidade('')
      void queryClient.invalidateQueries({ queryKey: ['filiais'] })
    },
  })

  const toggleCatalogo = (id: number) => {
    setCatalogoSelecionado((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const erro =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível criar a filial.'
        : null

  const podeSalvar =
    nome.trim() &&
    cidade.trim() &&
    tipoId !== '' &&
    catalogoSelecionado.size > 0 &&
    !criarMutation.isPending

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 1, fontWeight: 700 }}>
        Unidades (filiais)
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        O código da unidade é gerado automaticamente (1, 2, 3…). Selecione o pacote de atividades
        padrão aplicado a cada nova auditoria nesta filial.
      </Typography>
      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Typography variant="subtitle2" sx={{ mb: 1.5, fontWeight: 600 }}>
          Nova unidade (filial)
        </Typography>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: '1fr 1fr 240px' },
            gap: 2,
            alignItems: 'start',
          }}
        >
          <TextField
            label="Nome"
            size="small"
            fullWidth
            required
            value={nome}
            onChange={(e) => setNome(e.target.value)}
          />
          <TextField
            label="Cidade"
            size="small"
            fullWidth
            required
            value={cidade}
            onChange={(e) => setCidade(e.target.value)}
          />
          <TextField
            select
            label="Tipo de negócio"
            size="small"
            fullWidth
            required
            value={tipoId}
            onChange={(e) => setTipoId(e.target.value === '' ? '' : Number(e.target.value))}
          >
            {(tiposQuery.data?.items ?? []).map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>
        </Box>
        {tipoId !== '' && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              Atividades padrão da unidade
            </Typography>
            {catalogoQuery.isLoading && <CircularProgress size={24} />}
            {!catalogoQuery.isLoading && itensCatalogo.length === 0 && (
              <Alert severity="warning">
                Não há atividades ativas para este tipo. Cadastre em{' '}
                <Link component={RouterLink} to="/admin/catalogo-atividades">
                  Atividades padrão
                </Link>{' '}
                (use o tipo <strong>GERAL</strong> se a unidade for geral).
              </Alert>
            )}
            <FormGroup>
              {itensCatalogo.map((item) => (
                <FormControlLabel
                  key={item.id}
                  control={
                    <Checkbox
                      checked={catalogoSelecionado.has(item.id)}
                      onChange={() => toggleCatalogo(item.id)}
                    />
                  }
                  label={`${item.titulo} (${item.uuid.slice(0, 8)}…)`}
                />
              ))}
            </FormGroup>
          </Box>
        )}
        <Box sx={{ mt: 2 }}>
          <Button
            variant="contained"
            disabled={!podeSalvar}
            onClick={() => criarMutation.mutate()}
            sx={{ height: 40, px: 2.5 }}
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
      <Paper sx={{ overflow: 'hidden' }}>
        {filiaisQuery.isLoading ? (
          <Box sx={{ p: 4, display: 'flex', justifyContent: 'center' }}>
            <CircularProgress size={28} />
          </Box>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ width: 96 }}>Código</TableCell>
                <TableCell>Nome</TableCell>
                <TableCell>Cidade</TableCell>
                <TableCell>Tipo de negócio</TableCell>
                <TableCell sx={{ width: 96 }}>Ativa</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(filiaisQuery.data?.items ?? []).length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} sx={{ py: 3 }}>
                    <Typography variant="body2" color="text.secondary">
                      Nenhuma filial cadastrada.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
              {(filiaisQuery.data?.items ?? []).map((f) => {
                const tipo = tiposQuery.data?.items.find((t) => t.id === f.tipo_negocio_id)
                return (
                  <TableRow key={f.id} hover>
                    <TableCell sx={{ fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}>
                      {f.codigo}
                    </TableCell>
                    <TableCell>{f.nome}</TableCell>
                    <TableCell>{f.cidade}</TableCell>
                    <TableCell>
                      {tipo ? `${tipo.codigo} — ${tipo.nome}` : f.tipo_negocio_id}
                    </TableCell>
                    <TableCell>{f.ativa ? 'Sim' : 'Não'}</TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        )}
      </Paper>
    </AppShell>
  )
}